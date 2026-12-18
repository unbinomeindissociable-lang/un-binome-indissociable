import { createElement } from "react";
import { View } from "react-native";

// Web: the official YouTube iframe player.
export function YouTubeEmbed({ id, title }: { id: string; title: string }) {
  return (
    <View style={{ width: "100%", aspectRatio: 16 / 9 }}>
      {createElement("iframe", {
        src: `https://www.youtube.com/embed/${id}?rel=0`,
        title,
        allow: "accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture",
        allowFullScreen: true,
        style: { border: 0, width: "100%", height: "100%" },
      })}
    </View>
  );
}
