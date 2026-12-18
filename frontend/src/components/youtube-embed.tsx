import { View } from "react-native";
import { WebView } from "react-native-webview";

// The YouTube player requires a referrer: load the official iframe from an HTML page with a base URL.
const BASE = process.env.EXPO_PUBLIC_BACKEND_URL || "https://www.youtube.com";

export function YouTubeEmbed({ id, title }: { id: string; title: string }) {
  const html = `<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><style>html,body{margin:0;background:#000;height:100%}iframe{border:0;width:100%;height:100%}</style></head><body><iframe src="https://www.youtube.com/embed/${id}?playsinline=1&rel=0" title="${title.replace(/"/g, "&quot;")}" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" allowfullscreen></iframe></body></html>`;
  return (
    <View style={{ width: "100%", aspectRatio: 16 / 9 }}>
      <WebView source={{ html, baseUrl: BASE }} allowsFullscreenVideo allowsInlineMediaPlayback mediaPlaybackRequiresUserAction={false} javaScriptEnabled style={{ flex: 1 }} />
    </View>
  );
}
