import { useQuery } from "@tanstack/react-query";
import { Image } from "expo-image";
import { LinearGradient } from "expo-linear-gradient";
import { useLocalSearchParams, useRouter } from "expo-router";
import { Pressable, ScrollView, Text, View } from "react-native";
import Animated, { FadeInDown } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api, ContentItem } from "@/src/api";
import { SceneArt } from "@/src/components/illustrations";
import { Badge, Container, Icon, StateView } from "@/src/components/ui";
import { specialtyIcon, specialtyImage } from "@/src/constants";
import { fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";

export default function SpecialtyScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const styles = useStyles();
  const spec = useQuery({ queryKey: ["content", "specialties", id], queryFn: () => api<ContentItem>(`/content/specialties/${id}`) });
  const themes = useQuery({ queryKey: ["content", "themes", id], queryFn: () => api<ContentItem[]>(`/content/themes?parent_id=${id}`) });
  const s = spec.data;

  return (
    <View style={styles.root} testID="specialty-screen">
      <View style={styles.hero}>
        {s && specialtyImage(s.code) ? (
          <Image source={{ uri: specialtyImage(s.code) }} style={styles.abs} contentFit="cover" transition={250} />
        ) : s ? <View style={styles.abs}><SceneArt code={s.code} align="xMidYMax" /></View> : null}
        <LinearGradient colors={["transparent", colors.scrim]} style={styles.abs} />
        <Container style={[styles.heroInner, { paddingTop: insets.top + spacing.sm }]}>
          <Pressable testID="specialty-back-button" onPress={() => (router.canGoBack() ? router.back() : router.replace("/(tabs)/library"))} style={styles.back}>
            <Icon name="arrow-left" size={24} color={colors.onBrandPrimary} />
          </Pressable>
          {s ? (
            <View style={{ gap: spacing.sm }}>
              <View style={styles.tag}><Icon name={specialtyIcon(s.code)} size={16} color={colors.onBrandSecondary} /><Text style={styles.tagText}>Spécialité</Text></View>
              <Text style={styles.title} testID="specialty-title">{s.title}</Text>
            </View>
          ) : null}
        </Container>
      </View>
      <ScrollView contentContainerStyle={{ padding: spacing.lg, paddingBottom: insets.bottom + spacing.xl }}>
        <Container style={{ gap: spacing.md }}>
          <StateView loading={spec.isLoading} error={spec.error} onRetry={spec.refetch} />
          {s?.description ? <Text style={styles.desc}>{s.description}</Text> : null}
          {s ? <Text style={styles.section}>Thèmes</Text> : null}
          <StateView
            loading={themes.isLoading}
            error={themes.error}
            onRetry={themes.refetch}
            empty={!!themes.data && themes.data.length === 0}
            emptyText="Aucun thème publié pour le moment. Les contenus seront ajoutés prochainement."
          />
          {(themes.data ?? []).map((t, i) => (
            <Animated.View key={t.id} entering={FadeInDown.delay(i * 60)}>
              <Pressable testID={`theme-row-${t.id}`} onPress={() => router.push(`/theme/${t.id}`)} style={({ pressed }) => [styles.row, pressed && { transform: [{ translateY: 2 }] }]}>
                <View style={styles.num}><Text style={styles.numText}>{i + 1}</Text></View>
                <View style={{ flex: 1, gap: 4 }}>
                  <Text style={styles.rowTitle}>{t.title}</Text>
                  {t.description ? <Text style={styles.rowDesc} numberOfLines={2}>{t.description}</Text> : null}
                  <Badge label={`${t.children_count ?? 0} chapitre${(t.children_count ?? 0) > 1 ? "s" : ""}`} />
                </View>
                <Icon name="chevron-right" size={26} color={colors.muted} />
              </Pressable>
            </Animated.View>
          ))}
        </Container>
      </ScrollView>
    </View>
  );
}

const useStyles = makeStyles((colors) => ({
  root: { flex: 1, backgroundColor: colors.surface },
  hero: { height: 300, backgroundColor: colors.brandPrimary },
  abs: { position: "absolute", top: 0, left: 0, right: 0, bottom: 0 },
  heroInner: { flex: 1, paddingHorizontal: spacing.lg, paddingBottom: spacing.xl, justifyContent: "space-between" },
  back: { width: 44, height: 44, borderRadius: 22, backgroundColor: "rgba(0,0,0,0.35)", alignItems: "center", justifyContent: "center" },
  tag: { flexDirection: "row", gap: 4, alignItems: "center", alignSelf: "flex-start", backgroundColor: colors.brandSecondary, paddingHorizontal: spacing.sm, paddingVertical: 4, borderRadius: radius.pill },
  tagText: { fontFamily: fonts.text, fontWeight: "800", fontSize: 12, color: colors.onBrandSecondary },
  title: { fontFamily: fonts.display, fontWeight: "700", fontSize: 32, color: colors.onBrandPrimary },
  desc: { fontFamily: fonts.text, fontSize: 16, lineHeight: 24, color: colors.onSurfaceSecondary },
  section: { fontFamily: fonts.display, fontWeight: "600", fontSize: 20, color: colors.onSurface, marginTop: spacing.sm },
  row: { flexDirection: "row", alignItems: "center", gap: spacing.md, padding: spacing.lg, borderRadius: radius.md, borderWidth: 2, borderBottomWidth: 4, borderColor: colors.border, backgroundColor: colors.surface },
  num: { width: 44, height: 44, borderRadius: 22, backgroundColor: colors.brandPrimary, alignItems: "center", justifyContent: "center" },
  numText: { fontFamily: fonts.display, fontWeight: "700", fontSize: 18, color: colors.onBrandPrimary },
  rowTitle: { fontFamily: fonts.display, fontWeight: "600", fontSize: 17, color: colors.onSurface },
  rowDesc: { fontFamily: fonts.text, fontSize: 14, color: colors.muted },
}));
