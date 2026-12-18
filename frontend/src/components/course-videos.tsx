import * as Linking from "expo-linking";
import { Platform, Pressable, Text, View } from "react-native";

import { Icon } from "@/src/components/ui";
import { YouTubeEmbed } from "@/src/components/youtube-embed";
import { fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";

type Video = { id: string; title: string; channel: string; owner?: string };

function openVideo(id: string) {
  const url = `https://www.youtube.com/watch?v=${id}`;
  if (Platform.OS === "web") window.open(url, "_blank", "noopener");
  else Linking.openURL(url);
}

/** Official YouTube embeds attached to a course, with title, channel, link and rights notice. */
export function CourseVideos({ videos }: { videos: Video[] }) {
  const styles = useStyles();
  const { colors } = useTheme();
  return (
    <View style={{ gap: spacing.lg }} testID="course-videos">
      <Text style={styles.section}>Vidéo{videos.length > 1 ? "s" : ""}</Text>
      <View style={styles.warn} testID="videos-disclaimer">
        <Icon name="alert-circle-outline" size={18} color={colors.warning} />
        <Text style={styles.warnText}>Les vidéos peuvent ne pas être à jour et servent uniquement à illustrer la scène. Se baser sur le contenu du cours.</Text>
      </View>
      {videos.map((v) => (
        <View key={v.id} style={styles.card} testID={`course-video-${v.id}`}>
          <YouTubeEmbed id={v.id} title={v.title} />
          <View style={styles.meta}>
            <Text style={styles.title}>{v.title}</Text>
            <Text style={styles.channel}>{v.channel}</Text>
            <Pressable onPress={() => openVideo(v.id)} style={styles.link} testID={`video-link-${v.id}`} hitSlop={8}>
              <Icon name="youtube" size={18} color={colors.brandSecondary} />
              <Text style={styles.linkText}>Voir sur YouTube</Text>
            </Pressable>
            <Text style={styles.rights}>Vidéo propriété de {v.owner ?? "la Sécurité civile"}. Tous droits réservés.</Text>
          </View>
        </View>
      ))}
    </View>
  );
}

const useStyles = makeStyles((colors) => ({
  section: { fontFamily: fonts.display, fontWeight: "600", fontSize: 20, color: colors.onSurface },
  card: { borderRadius: radius.md, overflow: "hidden", borderWidth: 2, borderColor: colors.border, backgroundColor: colors.surface },
  meta: { padding: spacing.md, gap: 4 },
  title: { fontFamily: fonts.display, fontWeight: "600", fontSize: 16, color: colors.onSurface },
  channel: { fontFamily: fonts.text, fontWeight: "700", fontSize: 13, color: colors.muted },
  link: { flexDirection: "row", alignItems: "center", gap: 6, minHeight: 44 },
  linkText: { fontFamily: fonts.text, fontWeight: "800", fontSize: 14, color: colors.brandSecondary },
  warn: { flexDirection: "row", gap: spacing.sm, alignItems: "flex-start", padding: spacing.md, borderRadius: radius.md, backgroundColor: colors.warningSoft },
  warnText: { flex: 1, fontFamily: fonts.text, fontWeight: "700", fontSize: 13, lineHeight: 18, color: colors.onSurface },
  rights: { fontFamily: fonts.text, fontSize: 11, color: colors.muted, fontStyle: "italic" },
}));
