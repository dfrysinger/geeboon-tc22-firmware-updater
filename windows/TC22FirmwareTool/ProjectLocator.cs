namespace TC22FirmwareTool;

internal static class ProjectLocator
{
    public static string Find(string startDirectory)
    {
        var overrideDirectory = Environment.GetEnvironmentVariable("TC22_PROJECT_DIR");
        if (!string.IsNullOrWhiteSpace(overrideDirectory))
        {
            return RequireProject(overrideDirectory);
        }

        var supportDirectory = Path.Combine(startDirectory, "Support");
        if (IsProject(supportDirectory))
        {
            return supportDirectory;
        }

        for (var directory = new DirectoryInfo(startDirectory);
             directory is not null;
             directory = directory.Parent)
        {
            if (IsProject(directory.FullName))
            {
                return directory.FullName;
            }
        }

        throw new DirectoryNotFoundException(
            "Can't find geeboon_editor.py. Rebuild the app with \"Make Windows App.cmd\" from the project folder.");
    }

    private static string RequireProject(string directory)
    {
        var fullPath = Path.GetFullPath(directory);
        if (IsProject(fullPath))
        {
            return fullPath;
        }

        throw new DirectoryNotFoundException(
            $"TC22_PROJECT_DIR does not point to a Geeboon project folder: {fullPath}");
    }

    private static bool IsProject(string directory) =>
        File.Exists(Path.Combine(directory, "geeboon_editor.py")) &&
        File.Exists(Path.Combine(directory, "Geeboon Theme Editor.cmd"));
}
