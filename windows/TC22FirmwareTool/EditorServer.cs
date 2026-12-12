using System.Diagnostics;
using System.Net;
using System.Text;

namespace TC22FirmwareTool;

internal sealed class EditorServer : IDisposable
{
    private readonly Func<ProcessStartInfo> _startInfo;
    private readonly Uri _editorUri;
    private readonly string _expectedPageText;
    private readonly string? _wrapperToken;
    private readonly TimeSpan _startupTimeout;
    private readonly StringBuilder _output = new();
    private readonly object _outputLock = new();
    private Process? _process;

    public EditorServer(string projectDirectory, int port = 8765)
    {
        _wrapperToken = Guid.NewGuid().ToString("N");
        _startInfo = () => CreateStartInfo(projectDirectory, port, _wrapperToken);
        _editorUri = new Uri($"http://127.0.0.1:{port}/");
        _expectedPageText = "<title>Unofficial TC22 Firmware Tool</title>";
        _startupTimeout = TimeSpan.FromMinutes(5);
    }

    internal EditorServer(
        ProcessStartInfo startInfo,
        Uri editorUri,
        string expectedPageText,
        TimeSpan startupTimeout,
        string? wrapperToken = null)
        : this(() => startInfo, editorUri, expectedPageText, startupTimeout, wrapperToken)
    {
    }

    private EditorServer(
        Func<ProcessStartInfo> startInfo,
        Uri editorUri,
        string expectedPageText,
        TimeSpan startupTimeout,
        string? wrapperToken)
    {
        _startInfo = startInfo;
        _editorUri = editorUri;
        _expectedPageText = expectedPageText;
        _startupTimeout = startupTimeout;
        _wrapperToken = wrapperToken;
    }

    public event Action<string>? StatusChanged;

    internal int? ProcessId => _process?.Id;

    public async Task<Uri> StartAsync(CancellationToken cancellationToken)
    {
        if (_process is not null)
        {
            throw new InvalidOperationException("The editor server has already been started.");
        }

        var process = new Process
        {
            StartInfo = _startInfo(),
            EnableRaisingEvents = true,
        };
        process.OutputDataReceived += (_, args) => ReceiveOutput(args.Data);
        process.ErrorDataReceived += (_, args) => ReceiveOutput(args.Data);

        try
        {
            if (!process.Start())
            {
                throw new InvalidOperationException("Windows did not start the editor process.");
            }
        }
        catch
        {
            process.Dispose();
            throw;
        }

        _process = process;
        process.BeginOutputReadLine();
        process.BeginErrorReadLine();

        using var timeout = new CancellationTokenSource(_startupTimeout);
        using var linked = CancellationTokenSource.CreateLinkedTokenSource(
            cancellationToken,
            timeout.Token);
        using var http = new HttpClient(new HttpClientHandler
        {
            UseProxy = false,
        })
        {
            Timeout = TimeSpan.FromSeconds(2),
        };

        while (true)
        {
            cancellationToken.ThrowIfCancellationRequested();
            if (process.HasExited)
            {
                process.WaitForExit();
                throw new InvalidOperationException(ExitMessage(process.ExitCode));
            }

            try
            {
                using var response = await http.GetAsync(_editorUri, linked.Token);
                var page = await response.Content.ReadAsStringAsync(linked.Token);
                var tokenMatches = _wrapperToken is null ||
                    response.Headers.TryGetValues("X-TC22-Wrapper-Token", out var values) &&
                    values.SingleOrDefault() == _wrapperToken;
                if (response.StatusCode == HttpStatusCode.OK &&
                    tokenMatches &&
                    page.Contains(_expectedPageText, StringComparison.Ordinal))
                {
                    return _editorUri;
                }
            }
            catch (OperationCanceledException) when (!cancellationToken.IsCancellationRequested)
            {
                if (timeout.IsCancellationRequested)
                {
                    throw new TimeoutException(
                        $"The editor did not start within {_startupTimeout.TotalMinutes:0.#} minutes.\n\n{Output()}");
                }

                // A single HTTP attempt timed out; the server may still be starting.
            }
            catch (HttpRequestException)
            {
                // The listener is not ready yet.
            }

            try
            {
                await Task.Delay(200, linked.Token);
            }
            catch (OperationCanceledException) when (
                timeout.IsCancellationRequested &&
                !cancellationToken.IsCancellationRequested)
            {
                throw new TimeoutException(
                    $"The editor did not start within {_startupTimeout.TotalMinutes:0.#} minutes.\n\n{Output()}");
            }
        }
    }

    internal static ProcessStartInfo CreateStartInfo(
        string projectDirectory,
        int port,
        string wrapperToken = "test-wrapper-token")
    {
        var launcher = Path.Combine(projectDirectory, "Geeboon Theme Editor.cmd");
        if (!File.Exists(launcher))
        {
            throw new FileNotFoundException("Can't find the Windows editor launcher.", launcher);
        }

        var startInfo = new ProcessStartInfo
        {
            FileName = Environment.GetEnvironmentVariable("ComSpec") ?? "cmd.exe",
            WorkingDirectory = projectDirectory,
            UseShellExecute = false,
            CreateNoWindow = true,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            Arguments =
                $"/d /s /c \"\"{launcher}\" --port {port} --no-browser --wrapper-token {wrapperToken}\"",
        };
        return startInfo;
    }

    private void ReceiveOutput(string? line)
    {
        if (line is null)
        {
            return;
        }

        lock (_outputLock)
        {
            _output.AppendLine(line);
            if (_output.Length > 8000)
            {
                _output.Remove(0, _output.Length - 8000);
            }
        }

        if (line.Contains("creating the editor", StringComparison.OrdinalIgnoreCase))
        {
            StatusChanged?.Invoke("Creating the private Python environment…");
        }
        else if (line.Contains("installing the editor", StringComparison.OrdinalIgnoreCase))
        {
            StatusChanged?.Invoke("Installing the editor's Python packages…");
        }
        else if (line.Contains("Starting the editor", StringComparison.OrdinalIgnoreCase))
        {
            StatusChanged?.Invoke("Starting the editor…");
        }
    }

    private string ExitMessage(int exitCode)
    {
        var detail = Output();
        if (detail.Contains("address already in use", StringComparison.OrdinalIgnoreCase))
        {
            return "Another copy of the editor is already running. Quit it and open this app again.";
        }

        return detail.Length == 0
            ? $"The editor stopped during startup (exit code {exitCode})."
            : $"The editor stopped during startup (exit code {exitCode}).\n\n{detail}";
    }

    private string Output()
    {
        lock (_outputLock)
        {
            return _output.ToString().Trim();
        }
    }

    public void Dispose()
    {
        var process = _process;
        _process = null;
        if (process is null)
        {
            return;
        }

        try
        {
            if (!process.HasExited)
            {
                process.Kill(entireProcessTree: true);
                process.WaitForExit(5000);
            }
        }
        catch (InvalidOperationException)
        {
            // The process exited between the state check and the kill.
        }
        finally
        {
            process.Dispose();
        }
    }
}
