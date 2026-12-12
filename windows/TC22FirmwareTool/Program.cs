namespace TC22FirmwareTool;

internal static class Program
{
    [STAThread]
    private static void Main()
    {
        ApplicationConfiguration.Initialize();

        try
        {
            Application.Run(new MainForm(ProjectLocator.Find(AppContext.BaseDirectory)));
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
