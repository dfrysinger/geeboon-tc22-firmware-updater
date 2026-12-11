namespace TC22FirmwareTool;

internal static class NavigationPolicy
{
    public static bool IsInternal(Uri uri, Uri editorUri) =>
        uri.Scheme == Uri.UriSchemeHttp &&
        uri.Host == editorUri.Host &&
        uri.Port == editorUri.Port;

    public static bool CanOpenExternally(Uri uri) =>
        uri.Scheme == Uri.UriSchemeHttp ||
        uri.Scheme == Uri.UriSchemeHttps;
}
