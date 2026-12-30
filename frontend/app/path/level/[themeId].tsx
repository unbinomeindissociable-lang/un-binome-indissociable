import { useQuery } from "@tanstack/react-query";
import { Stack, useLocalSearchParams, useRouter } from "expo-router";
import { useCallback, useRef, useState } from "react";
import { ScrollView, Text, View } from "react-native";
import Animated, { FadeInDown } from "react-native-reanimated";

import { api } from "@/src/api";
import { LearningPath, PathLevel } from "@/src/components/learning-path";
import { IMAGES } from "@/src/constants";
import { Container, StateView } from "@/src/components/ui";
import { CONTENT_MAX_WIDTH, fonts, makeStyles, radius, spacing } from "@/src/theme";

/** Level 3: winding path of every course of a level, in order. */
export default function LevelPath() {
  const { themeId, category = "SUAP" } = useLocalSearchParams<{ themeId: string; category?: string }>();
  const router = useRouter();
  const styles = useStyles();
  const path = useQuery({ queryKey: ["me", "path", category], queryFn: () => api<{ levels: PathLevel[]; pass_percent: number }>(`/me/path?category=${category}`) });
  const level = path.data?.levels.find((l) => l.theme_id === themeId);
  const [width, setWidth] = useState(0);
  const scroll = useRef<ScrollView>(null);
  const top = useRef(0);
  const scrolled = useRef(false);

  const [toast, setToast] = useState<string | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const onLocked = useCallback(() => {
    setToast(`Épreuve verrouillée : validez d’abord l’épreuve précédente (QCM ≥ ${path.data?.pass_percent ?? 80} %).`);
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => setToast(null), 3500);
  }, [path.data?.pass_percent]);
  const onCourse = useCallback((id: string) => router.push({ pathname: "/course/[id]", params: { id, path: "1" } }), [router]);
  const onExam = useCallback(() => router.push({ pathname: "/quiz/[courseId]", params: { courseId: "path_exam", theme: themeId } }), [router, themeId]);
  const onCurrentY = useCallback((y: number) => {
    if (scrolled.current) return;
    scrolled.current = true;
    setTimeout(() => scroll.current?.scrollTo({ y: Math.max(0, top.current + y - 260), animated: true }), 300);
  }, []);

  return (
    <View style={styles.root} testID="level-path-screen">
      <Stack.Screen options={{ headerShown: true, title: level?.short ?? "Parcours" }} />
      <ScrollView ref={scroll} contentContainerStyle={{ padding: spacing.lg, paddingBottom: spacing.xxl }}>
        <Container style={{ gap: spacing.md }}>
          <StateView loading={path.isLoading} error={path.error} onRetry={path.refetch} />
          {level && !level.unlocked ? <StateView empty emptyText="Ce niveau est verrouillé : validez d’abord le niveau précédent." /> : null}
          {level ? <Text style={styles.title}>{level.title}</Text> : null}
          {level ? <Text style={styles.sub}>Chaque étape se valide avec ≥ {path.data?.pass_percent} % au QCM (chaque essai engage 1 cœur, rendu si réussi), dans l’ordre. Le dernier point valide le niveau.</Text> : null}
          <View onLayout={(e) => { top.current = e.nativeEvent.layout.y; setWidth(Math.min(e.nativeEvent.layout.width, CONTENT_MAX_WIDTH)); }}>
            {level?.unlocked && width ? <LearningPath level={level} width={width} onCourse={onCourse} onExam={onExam} onLocked={onLocked} onCurrentY={onCurrentY} vehicle={category === "SUAP" || !category ? IMAGES.vsav : IMAGES.fpt} /> : null}
          </View>
        </Container>
      </ScrollView>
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
  title: { fontFamily: fonts.display, fontWeight: "600", fontSize: 20, color: colors.onSurface },
  sub: { fontFamily: fonts.text, fontWeight: "700", fontSize: 13, color: colors.muted },
  toastWrap: { position: "absolute", left: spacing.lg, right: spacing.lg, bottom: spacing.xxl },
  toast: { padding: spacing.md, overflow: "hidden", borderRadius: radius.md, backgroundColor: colors.warningSoft, fontFamily: fonts.text, fontWeight: "700", color: colors.onSurface },
}));
