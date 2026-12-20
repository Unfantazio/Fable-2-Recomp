using System.Globalization;
using Fable2Launcher.Constants;

namespace Fable2Launcher;

public static class GraphicsSettings
{
    public const string AllowTearingKey = "d3d12_allow_variable_refresh_rate_and_tearing";
    public const string PrewarmKey = "rt_pipeline_prewarm";
    public const string FreshFramesKey = "d3d12_prefer_fresh_frames";
    public const string UploadOverlapKey = "d3d12_overlap_texture_uploads";

    public static bool HasUploadOverlapOption(string directory) =>
        ContainsOption(Path.Combine(directory, "rexgpu-xenos.dll"), UploadOverlapKey);

    public const string DirectDepthKey = "d3d12_load_depth_directly";

    public static bool HasDirectDepthOption(string directory) =>
        ContainsOption(Path.Combine(directory, "rexgpu-xenos.dll"), DirectDepthKey);

    public static bool HasFreshFramesOption(string directory) =>
        ContainsOption(Path.Combine(directory, "rexruntime.dll"), FreshFramesKey) &&
        ContainsOption(Path.Combine(directory, "rexgpu-xenos.dll"), FreshFramesKey);

    // Older plugins have no such cvar. Check for its registration string
    // once when selecting a game, without loading a DLL into the launcher.
    public static bool HasPrewarmOption(string directory) =>
        ContainsOption(Path.Combine(directory, "rexgpu-xenos.dll"), PrewarmKey);

    public const string TransitionWaitKey = "shorten_transition_wait";

    public static bool HasTransitionWaitOption(string directory) =>
        ContainsOption(Path.Combine(directory, UpgradePaths.Game), TransitionWaitKey);

    private static bool ContainsOption(string path, string name)
    {
        try
        {
            if (!File.Exists(path)) return false;
            using var file = File.OpenRead(path);
            byte[] key = System.Text.Encoding.ASCII.GetBytes(name + "\0");
            byte[] buffer = new byte[65536];
            int carry = 0;
            int read;
            while ((read = file.Read(buffer, carry, buffer.Length - carry)) > 0)
            {
                var bytes = buffer.AsSpan(0, read + carry);
                if (bytes.IndexOf(key) >= 0) return true;
                carry = Math.Min(bytes.Length, key.Length - 1);
                bytes[^carry..].CopyTo(buffer);
            }
        }
        catch (IOException) { }
        catch (UnauthorizedAccessException) { }
        return false;
    }

    public static readonly string[] ManagedKeys =
    [
        "resolution", "window_width", "window_height", "resolution_scale",
        "anisotropic_override", "swap_post_effect", "vsync", "fullscreen", "fullscreen_exclusive",
        "frame_limit", "guest_vblank_pacing", "host_frame_limit", AllowTearingKey, PrewarmKey, FreshFramesKey,
        UploadOverlapKey, DirectDepthKey,
        // The footer's Renderer picker: the game's gpu_plugin cvar -- "xenos"
        // (D3D12 on Windows, Vulkan on Linux) or "xenos-vulkan" (Vulkan). It
        // is an SDK cvar, not a GraphicsSettings value: CollectSettings()
        // adds it verbatim, there is nothing here to validate or reformat.
        "gpu_plugin"
    ];

    public static Dictionary<string, string> Create(string resolution, string scale,
        string anisotropic, string antiAliasing, string displayMode, bool vsync,
        string frameLimit = "0", string hostFrameLimit = "0", bool? preventTearing = null,
        bool? prewarm = null, bool? freshFrames = null, bool? uploadOverlap = null,
        bool? directDepth = null)
    {
        (int width, int height) = resolution switch
        {
            "720p" => (1280, 720), "1080p" => (1920, 1080),
            "1440p" => (2560, 1440), "4k" => (3840, 2160),
            _ => throw new ArgumentException("Unknown output resolution")
        };
        if (!new[] { "1", "2", "3", "4" }.Contains(scale) ||
            !new[] { "-1", "1", "2", "3", "4", "5" }.Contains(anisotropic) ||
            !new[] { "none", "fxaa", "fxaa_extreme" }.Contains(antiAliasing) ||
            !new[] { "windowed", "borderless", "exclusive" }.Contains(displayMode) ||
            !GraphicsOptions.FrameLimits.Any(option => option.Value == frameLimit) ||
            !GraphicsOptions.HostFrameLimits.Any(option => option.Value == hostFrameLimit))
            throw new ArgumentException("Unsupported graphics setting");

        var settings = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
        {
            // Presentation size is independent from the guest's original 720p mode.
            ["resolution"] = "\"\"",
            ["window_width"] = width.ToString(CultureInfo.InvariantCulture),
            ["window_height"] = height.ToString(CultureInfo.InvariantCulture),
            ["resolution_scale"] = scale,
            ["anisotropic_override"] = anisotropic,
            ["swap_post_effect"] = $"\"{antiAliasing}\"",
            ["vsync"] = vsync.ToString().ToLowerInvariant(),
            ["frame_limit"] = frameLimit,
            // Fable waits for two guest vblanks per frame. Legacy 60-Hz
            // guest pacing therefore caps it at 30 even with a 60-FPS limiter.
            // This does not disable the user's host presentation VSync.
            ["guest_vblank_pacing"] = (frameLimit == "30").ToString().ToLowerInvariant(),
            ["host_frame_limit"] = hostFrameLimit,
            ["fullscreen"] = (displayMode != "windowed").ToString().ToLowerInvariant(),
            ["fullscreen_exclusive"] = (displayMode == "exclusive").ToString().ToLowerInvariant()
        };
        if (preventTearing.HasValue)
            settings[AllowTearingKey] = preventTearing.Value ? "false" : "true";
        if (prewarm.HasValue)
            settings[PrewarmKey] = prewarm.Value ? "true" : "false";
        if (freshFrames.HasValue)
            settings[FreshFramesKey] = freshFrames.Value ? "true" : "false";
        if (uploadOverlap.HasValue)
            settings[UploadOverlapKey] = uploadOverlap.Value ? "true" : "false";
        if (directDepth.HasValue)
            settings[DirectDepthKey] = directDepth.Value ? "true" : "false";
        return settings;
    }
}
