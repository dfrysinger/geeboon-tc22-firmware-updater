namespace TC22FirmwareTool;

internal static class Program
{
    [STAThread]
    private static void Main(string[] args)
    {
        var file = args.FirstOrDefault(ThemeFiles.CanOpen);
        using var single = new Mutex(true, ThemeFiles.MutexName, out var first);
        if (!first && ThemeFiles.SendToRunningApp(file))
        {
            return;
        }

        ApplicationConfiguration.Initialize();
        ThemeFiles.Register(Environment.ProcessPath ?? Application.ExecutablePath);

        try
        {
            Application.Run(new MainForm(ProjectLocator.Find(AppContext.BaseDirectory), file));
        }
        catch (Exception error)
        {
            MessageBox.Show(
                error.Message,
                "Unofficial TC22 Firmware Tool",
                MessageBoxButtons.OK,
                MessageBoxIcon.Error);
        }
    }
}
