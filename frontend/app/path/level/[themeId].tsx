import { useQuery } from "@tanstack/react-query";
import { Stack, useLocalSearchParams, useRouter } from "expo-router";
import { useCallback, useRef, useState } from "react";
import { ScrollView, Text, View } from "react-native";

import { api } from "@/src/api";
import { LearningPath, PathLevel } from "@/src/components/learning-path";
import { Container, StateView } from "@/src/components/ui";
import { CONTENT_MAX_WIDTH, fonts, makeStyles, spacing } from "@/src/theme";

/** Level 3: winding path of every course of a level, in order. */
export default function LevelPath() {
  const { themeId } = useLocalSearchParams<{ themeId: string }>();
  const router = useRouter();
  const styles = useStyles();
  const path = useQuery({ queryKey: ["me", "path"], queryFn: () => api<{ levels: PathLevel[]; pass_percent: number }>("/me/path") });
  const level = path.data?.levels.find((l) => l.theme_id === themeId);
  const [width, setWidth] = useState(0);
  const scroll = useRef<ScrollView>(null);
  const top = useRef(0);
  const scrolled = useRef(false);

  const onCourse = useCallback((id: string) => router.push(`/course/${id}`), [router]);
  const onExam = useCallback(() => router.push({ pathname: "/quiz/[courseId]", params: { courseId: "exam", theme: themeId } }), [router, themeId]);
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
          {level ? <Text style={styles.sub}>Validation du niveau : examen ≥ {path.data?.pass_percent} % (dernier point du parcours).</Text> : null}
          <View onLayout={(e) => { top.current = e.nativeEvent.layout.y; setWidth(Math.min(e.nativeEvent.layout.width, CONTENT_MAX_WIDTH)); }}>
            {level?.unlocked && width ? <LearningPath level={level} width={width} onCourse={onCourse} onExam={onExam} onCurrentY={onCurrentY} /> : null}
          </View>
        </Container>
      </ScrollView>
    </View>
  );
}

const useStyles = makeStyles((colors) => ({
  root: { flex: 1, backgroundColor: colors.surface },
  title: { fontFamily: fonts.display, fontWeight: "600", fontSize: 20, color: colors.onSurface },
  sub: { fontFamily: fonts.text, fontWeight: "700", fontSize: 13, color: colors.muted },
}));
