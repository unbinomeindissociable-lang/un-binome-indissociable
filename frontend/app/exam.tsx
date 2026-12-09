import { useQuery } from "@tanstack/react-query";
import { useRouter } from "expo-router";
import { Pressable, ScrollView, Text, View } from "react-native";
import Animated, { FadeInDown } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api, ContentItem } from "@/src/api";
import { Container, Icon, ScreenHeader, StateView } from "@/src/components/ui";
import { fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";

/** Choose the PSE level for a timed 30-question mock exam. */
export default function ExamScreen() {
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const styles = useStyles();
  const specs = useQuery({ queryKey: ["content", "specialties"], queryFn: () => api<ContentItem[]>("/content/specialties") });
  const suap = specs.data?.find((s) => s.code === "SUAP");
  const themes = useQuery({
    queryKey: ["content", "themes", suap?.id],
    enabled: !!suap,
    queryFn: () => api<ContentItem[]>(`/content/themes?parent_id=${suap!.id}`),
  });

  return (
    <View style={styles.root} testID="exam-screen">
      <ScreenHeader title="Examen blanc" subtitle="SUAP · PSE" onBack={() => (router.canGoBack() ? router.back() : router.replace("/(tabs)"))} />
      <ScrollView contentContainerStyle={{ padding: spacing.lg, paddingBottom: insets.bottom + spacing.xl }}>
        <Container style={{ gap: spacing.lg }}>
          <View style={styles.rules}>
            {[
              ["help-circle-outline", "Jusqu’à 30 questions tirées au hasard dans tout le niveau"],
              ["timer-outline", "30 minutes chrono, l’examen se termine automatiquement"],
              ["eye-off-outline", "Correction détaillée uniquement à la fin"],
            ].map(([icon, text]) => (
              <View key={text} style={styles.rule}>
                <Icon name={icon as any} size={22} color={colors.brandSecondary} />
                <Text style={styles.ruleText}>{text}</Text>
              </View>
            ))}
          </View>
          <StateView loading={specs.isLoading || themes.isLoading} error={specs.error || themes.error} empty={!!themes.data && themes.data.length === 0} emptyText="Aucun niveau PSE disponible." />
          {(themes.data ?? []).map((t, i) => (
            <Animated.View key={t.id} entering={FadeInDown.delay(i * 90).springify()}>
              <Pressable testID={`exam-start-${i + 1}`} onPress={() => router.push(`/quiz/exam?theme=${t.id}`)} style={({ pressed }) => [styles.card, i === 1 && styles.card2, pressed && { transform: [{ translateY: 3 }] }]}>
                <View style={styles.badge}><Text style={styles.badgeText}>{(t.title ?? "").split(" — ")[0]}</Text></View>
                <Text style={styles.title}>{(t.title ?? "").split(" — ")[1] ?? t.title}</Text>
                <View style={styles.go}>
                  <Text style={styles.goText}>Commencer l’examen</Text>
                  <Icon name="arrow-right" size={20} color={colors.onBrandPrimary} />
                </View>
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
  rules: { padding: spacing.lg, borderRadius: radius.md, backgroundColor: colors.surfaceSecondary, gap: spacing.md },
  rule: { flexDirection: "row", alignItems: "center", gap: spacing.md },
  ruleText: { flex: 1, fontFamily: fonts.text, fontWeight: "700", fontSize: 14, color: colors.onSurfaceSecondary },
  card: { padding: spacing.xl, borderRadius: radius.lg, backgroundColor: colors.brandPrimary, gap: spacing.md, borderBottomWidth: 5, borderBottomColor: colors.brandPrimaryDeep },
  card2: { backgroundColor: colors.brandSecondary, borderBottomColor: colors.brandSecondaryDeep },
  badge: { alignSelf: "flex-start", backgroundColor: colors.surface, paddingHorizontal: spacing.md, paddingVertical: 4, borderRadius: radius.pill },
  badgeText: { fontFamily: fonts.display, fontWeight: "700", fontSize: 16, color: colors.brandPrimary },
  title: { fontFamily: fonts.display, fontWeight: "600", fontSize: 20, color: colors.onBrandPrimary },
  go: { flexDirection: "row", alignItems: "center", gap: spacing.sm },
  goText: { fontFamily: fonts.text, fontWeight: "800", fontSize: 15, color: colors.onBrandPrimary },
}));
