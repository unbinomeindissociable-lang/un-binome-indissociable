import { useQuery } from "@tanstack/react-query";
import { Redirect, Stack, useLocalSearchParams, useRouter } from "expo-router";
import { useRef, useState } from "react";
import { Pressable, Text, View } from "react-native";
import Animated, { FadeInDown } from "react-native-reanimated";

import { api } from "@/src/api";
import { PathLevel } from "@/src/components/learning-path";
import { Container, Icon, StateView } from "@/src/components/ui";
import { fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";

const SUBTITLES: Record<string, string> = {
  SUAP: "Secours d’urgence et d’assistance aux personnes",
  INC: "Incendie · un niveau par guide (GTO puis doctrine GDO)",
  SR: "Secours routier · guide de doctrine opérationnelle (GDO 2025)",
  FDF: "Feux de forêts et d’espaces naturels · GTO, GNR et niveaux FDF / AER / DIH",
  JSP: "Jeunes sapeurs-pompiers et jeunes marins-pompiers",
  SPE: "Formations spécialisées · un niveau par spécialité",
  EMP: "Emplois opérationnels et d’encadrement",
  DOC: "Doctrine et références du corpus DGSCGC",
};
const TITLES: Record<string, string> = { INC: "INCENDIE", SR: "SECOURS ROUTIER", FDF: "FEUX DE FORÊT", JSP: "JSP / JMP", SPE: "SPÉCIALITÉS", EMP: "EMPLOIS ET ENCADREMENT", DOC: "DOCTRINE ET RÉFÉRENCES" };

/** Level 2: the chapters (PSC 1, PSE 1, PSE 2) of a category, each locked until the previous one is validated. */
export default function CategoryLevels() {
  const { category } = useLocalSearchParams<{ category: string }>();
  const router = useRouter();
  const styles = useStyles();
  const { colors } = useTheme();
  const path = useQuery({ queryKey: ["me", "path", category], queryFn: () => api<{ levels: PathLevel[]; pass_percent: number }>(`/me/path?category=${category}`) });
  const [toast, setToast] = useState<string | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const levels = path.data?.levels ?? [];

  const locked = (l: PathLevel, i: number) => {
    setToast(`${l.short} est verrouillé : validez d’abord le niveau ${levels[i - 1]?.short} (examen ≥ ${path.data?.pass_percent ?? 80} %).`);
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => setToast(null), 3500);
  };

  if (!SUBTITLES[category ?? ""]) return <Redirect href="/(tabs)" />; // removed or unknown category
  return (
    <View style={styles.root} testID="category-levels-screen">
      <Stack.Screen options={{ headerShown: true, title: TITLES[String(category)] ?? String(category) }} />
      <Animated.ScrollView contentContainerStyle={{ padding: spacing.lg, paddingBottom: spacing.xxl }}>
        <Container style={{ gap: spacing.md }}>
          <Text style={styles.sub}>{SUBTITLES[String(category)] ?? ""}</Text>
          <StateView loading={path.isLoading} error={path.error} onRetry={path.refetch}
            empty={!path.isLoading && !path.error && !levels.length}
            emptyText="Les cours de cette catégorie sont en cours de rédaction. Leur structure et leurs références officielles sont déjà consultables dans l’onglet Cours." />
          {levels.map((l, i) => {
            const total = l.chapters.reduce((a, c) => a + c.total, 0);
            const done = l.chapters.reduce((a, c) => a + c.done, 0);
            const pct = total ? Math.round((100 * done) / total) : 0;
            return (
              <Animated.View key={l.theme_id} entering={FadeInDown.delay(i * 80)}>
                <Pressable
                  testID={`level-card-${l.short.replace(" ", "").normalize("NFD").replace(/[\u0300-\u036f]/g, "")}`}
                  onPress={() => (l.unlocked ? router.push({ pathname: "/path/level/[themeId]", params: { themeId: l.theme_id, category } }) : locked(l, i))}
                  style={({ pressed }) => [styles.card, l.validated ? styles.cardDone : l.unlocked ? styles.cardOn : styles.cardOff, pressed && { transform: [{ translateY: 3 }], borderBottomWidth: 2 }]}
                >
                  <View style={[styles.badge, l.validated ? { backgroundColor: colors.success } : l.unlocked ? { backgroundColor: colors.brandSecondary } : { backgroundColor: colors.surfaceTertiary }]}>
                    <Icon name={l.validated ? "check-decagram" : l.unlocked ? "flag-checkered" : "lock"} size={28} color={l.unlocked ? colors.onBrandSecondary : colors.muted} />
                  </View>
                  <View style={{ flex: 1, gap: 4 }}>
                    <Text style={[styles.short, !l.unlocked && { color: colors.muted }]}>{l.short}</Text>
                    <Text style={styles.title} numberOfLines={2}>{l.title}</Text>
                    <View style={styles.bar}><View style={[styles.fill, { width: `${pct}%` }]} /></View>
                    <Text style={styles.meta}>
                      {l.validated ? "Niveau validé" : l.unlocked ? `${done}/${total} cours · meilleur examen ${l.best_exam} %` : `Verrouillé · valide le niveau ${levels[i - 1]?.short}`}
                    </Text>
                  </View>
                  <Icon name="chevron-right" size={24} color={colors.muted} />
                </Pressable>
              </Animated.View>
            );
          })}
        </Container>
      </Animated.ScrollView>
      {toast ? (
        <Animated.View entering={FadeInDown} style={styles.toastWrap} pointerEvents="none">
          <Text style={styles.toast} testID="path-locked-toast">{toast}</Text>
        </Animated.View>
      ) : null}
    </View>
  );
}

const useStyles = makeStyles((colors) => ({
  root: { flex: 1, backgroundColor: colors.surface },
  sub: { fontFamily: fonts.text, fontWeight: "700", fontSize: 14, color: colors.muted },
  card: { flexDirection: "row", alignItems: "center", gap: spacing.md, padding: spacing.lg, borderRadius: radius.lg, borderWidth: 2, borderBottomWidth: 5 },
  cardOn: { borderColor: colors.brandSecondary, backgroundColor: colors.surface },
  cardDone: { borderColor: colors.success, backgroundColor: colors.surface },
  cardOff: { borderColor: colors.border, backgroundColor: colors.surfaceSecondary },
  badge: { width: 56, height: 56, borderRadius: 28, alignItems: "center", justifyContent: "center" },
  short: { fontFamily: fonts.display, fontWeight: "700", fontSize: 20, color: colors.brandPrimary },
  title: { fontFamily: fonts.text, fontWeight: "700", fontSize: 13, color: colors.onSurfaceSecondary },
  bar: { height: 8, borderRadius: 4, backgroundColor: colors.surfaceTertiary, overflow: "hidden", marginTop: 4 },
  fill: { height: 8, borderRadius: 4, backgroundColor: colors.success },
  meta: { fontFamily: fonts.text, fontWeight: "700", fontSize: 12, color: colors.muted },
  toastWrap: { position: "absolute", left: spacing.lg, right: spacing.lg, bottom: spacing.xxl },
  toast: { padding: spacing.md, overflow: "hidden", borderRadius: radius.md, backgroundColor: colors.warningSoft, fontFamily: fonts.text, fontWeight: "700", color: colors.onSurface },
}));
