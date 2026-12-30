import { Image } from "expo-image";
import { useState } from "react";
import { Modal, Pressable, ScrollView, Text, useWindowDimensions, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { SourceNote } from "@/src/components/source-note";
import { Icon } from "@/src/components/ui";
import { fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";

const RATIO = 900 / 1273; // A4 page rendered at 900px wide
export const pageUrl = (p: number, dir = "rtn") => `${process.env.EXPO_PUBLIC_BACKEND_URL}/api/static/${dir}/p-${String(p).padStart(3, "0")}.jpg`;

/** Thumbnails of the official fiche pages (tables, illustrations); tap opens a zoomable reader. */
export function OfficialPages({ pages, code, dir, source, title, testID = "official-pages" }: { pages: number[]; code?: string | null; dir?: string | null; source?: string | null; title?: string; testID?: string }) {
  const styles = useStyles();
  const { colors } = useTheme();
  const insets = useSafeAreaInsets();
  const { width } = useWindowDimensions();
  const [open, setOpen] = useState<number | null>(null);
  const pageW = Math.min(width, 900);

  return (
    <View style={styles.card} testID={testID}>
      <View style={styles.head}>
        <Icon name="file-document-outline" size={22} color={colors.brandPrimary} />
        <View style={{ flex: 1 }}>
          <Text style={styles.title}>{title ?? `Fiche officielle ${code ?? ""}`}</Text>
          <Text style={styles.sub}>Tableaux, schémas et illustrations · {pages.length} page{pages.length > 1 ? "s" : ""}</Text>
        </View>
      </View>
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: spacing.md, paddingHorizontal: spacing.lg, paddingBottom: spacing.lg }}>
        {pages.map((p, i) => (
          <Pressable key={p} testID={`official-page-${i}`} onPress={() => setOpen(i)} style={({ pressed }) => [styles.thumb, pressed && { opacity: 0.85 }]}>
            <Image source={{ uri: pageUrl(p, dir ?? "rtn") }} style={{ width: 120, height: 120 / RATIO }} contentFit="cover" transition={200} />
            <Text style={styles.pageNo}>p. {p}</Text>
          </Pressable>
        ))}
      </ScrollView>
      {source ? <View style={{ paddingHorizontal: spacing.lg, paddingBottom: spacing.lg }}><SourceNote text={source} code={code} compact /></View> : null}

      <Modal visible={open !== null} animationType="slide" onRequestClose={() => setOpen(null)}>
        <View style={[styles.viewer, { paddingTop: insets.top }]} testID="official-pages-viewer">
          <View style={styles.vHead}>
            <View style={{ flex: 1 }}>
              <Text style={styles.vTitle}>{title ?? `Fiche ${code ?? ""}`}</Text>
              {source ? <Text style={styles.vSource} numberOfLines={2}>Source : {source}</Text> : null}
            </View>
            <Pressable testID="official-pages-close" onPress={() => setOpen(null)} style={styles.close} hitSlop={8}>
              <Icon name="close" size={26} color={colors.onSurfaceInverse} />
            </Pressable>
          </View>
          <ScrollView
            maximumZoomScale={3}
            minimumZoomScale={1}
            contentContainerStyle={{ paddingBottom: insets.bottom + spacing.lg, alignItems: "center", gap: spacing.sm }}
          >
            {pages.slice(open ?? 0).map((p) => (
              <Image key={p} source={{ uri: pageUrl(p, dir ?? "rtn") }} style={{ width: pageW, height: pageW / RATIO }} contentFit="contain" />
            ))}
          </ScrollView>
        </View>
      </Modal>
    </View>
  );
}

const useStyles = makeStyles((colors) => ({
  card: { borderRadius: radius.lg, borderWidth: 2, borderColor: colors.border, backgroundColor: colors.surfaceSecondary, overflow: "hidden" },
  head: { flexDirection: "row", alignItems: "center", gap: spacing.md, padding: spacing.lg },
  title: { fontFamily: fonts.display, fontWeight: "600", fontSize: 16, color: colors.onSurface },
  sub: { fontFamily: fonts.text, fontSize: 12, fontWeight: "700", color: colors.muted },
  thumb: { borderRadius: radius.sm, overflow: "hidden", borderWidth: 1, borderColor: colors.borderStrong, backgroundColor: colors.surface },
  pageNo: { fontFamily: fonts.text, fontWeight: "800", fontSize: 11, color: colors.muted, textAlign: "center", paddingVertical: 4 },
  viewer: { flex: 1, backgroundColor: colors.surfaceInverse },
  vHead: { flexDirection: "row", alignItems: "center", paddingHorizontal: spacing.lg, paddingVertical: spacing.sm },
  vSource: { fontFamily: fonts.text, fontSize: 11, color: colors.onSurfaceInverse, opacity: 0.75 },
  vTitle: { flex: 1, fontFamily: fonts.display, fontWeight: "600", fontSize: 18, color: colors.onSurfaceInverse },
  close: { width: 44, height: 44, alignItems: "center", justifyContent: "center" },
}));
