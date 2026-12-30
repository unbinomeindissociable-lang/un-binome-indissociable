import { useQuery } from "@tanstack/react-query";
import { useLocalSearchParams, useRouter } from "expo-router";
import { Linking, Platform, Pressable, ScrollView, Text, useWindowDimensions, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api, ContentItem } from "@/src/api";
import { Button, Container, Icon, ScreenHeader, StateView } from "@/src/components/ui";
import { SchemaView } from "@/src/components/schema-view";
import { OfficialPages } from "@/src/components/official-pages";
import { SourceNote } from "@/src/components/source-note";
import { CourseVideos } from "@/src/components/course-videos";
import { fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";

const openLink = (url: string) => (Platform.OS === "web" ? window.open(url, "_blank", "noopener") : Linking.openURL(url));

/** Lightweight formatting: "# " heading, "- " bullet, "| a | b |" table rows, other line = paragraph. */
function CourseTable({ rows }: { rows: string[][] }) {
  const styles = useStyles();
  const [head, ...body] = rows;
  const { width } = useWindowDimensions();
  const cols = Math.max(1, head.length);
  const cellW = Math.max(110, (Math.min(width, 760) - 2 * spacing.lg - 2) / cols);
  return (
    <ScrollView horizontal showsHorizontalScrollIndicator={false} testID="course-table">
      <View style={styles.table}>
        {[head, ...body].map((r, i) => (
          <View key={i} style={[styles.tr, i === 0 && styles.th, i > 0 && i % 2 === 0 && styles.trAlt]}>
            {r.map((cell, k) => (
              <Rich key={k} text={cell} style={[styles.td, { width: cellW }, i === 0 && styles.thText]} />
            ))}
          </View>
        ))}
      </View>
    </ScrollView>
  );
}

/** Inline **bold** spans. */
function Rich({ text, style }: { text: string; style: any }) {
  const parts = text.split(/(\*\*[^*]+\*\*)/g).filter(Boolean);
  return (
    <Text style={style}>
      {parts.map((p, k) => (p.startsWith("**") && p.endsWith("**") ? <Text key={k} style={{ fontWeight: "800" }}>{p.slice(2, -2)}</Text> : p))}
    </Text>
  );
}

function CourseBody({ text }: { text: string }) {
  const styles = useStyles();
  const blocks: ({ t: "line"; l: string } | { t: "table"; rows: string[][] })[] = [];
  for (const raw of text.split(/\n/)) {
    const l = raw.trim();
    if (l.startsWith("|")) {
      const cells = l.replace(/^\||\|$/g, "").split("|").map((c) => c.trim());
      if (cells.every((c) => /^:?-{2,}:?$/.test(c))) continue; // markdown separator row
      const last = blocks[blocks.length - 1];
      if (last?.t === "table") last.rows.push(cells);
      else blocks.push({ t: "table", rows: [cells] });
    } else if (l) blocks.push({ t: "line", l });
  }
  return (
    <View style={{ gap: spacing.md }}>
      {blocks.map((b, i) => {
        if (b.t === "table") return <CourseTable key={i} rows={b.rows} />;
        const l = b.l;
        const h = /^(#{1,4})\s+(.*)$/.exec(l);
        if (h) return <Text key={i} style={h[1].length === 1 ? styles.h : styles.h2}>{h[2].replace(/\*\*/g, "")}</Text>;
        if (/^[-*•]\s+/.test(l))
          return (
            <View key={i} style={styles.bulletRow}>
              <View style={styles.dot} />
              <Rich text={l.replace(/^[-*•]\s+/, "")} style={[styles.p, { flex: 1 }]} />
            </View>
          );
        return <Rich key={i} text={l} style={styles.p} />;
      })}
    </View>
  );
}

const STATUS_LABEL: Record<string, string> = { scan: "PDF scanné", absent: "lien inaccessible" };

/** Official references of the course: exact title, type, pages and direct PDF link. */
function References({ refs }: { refs: NonNullable<ContentItem["references"]> }) {
  const styles = useStyles();
  const { colors } = useTheme();
  return (
    <View style={styles.refs} testID="course-references">
      <Text style={styles.refsTitle}>Références officielles</Text>
      {refs.map((r, i) => (
        <Pressable key={i} onPress={() => openLink(r.url)} style={styles.refRow} testID={`course-ref-${i}`}>
          <Icon name="file-document-outline" size={20} color={colors.brandPrimary} />
          <View style={{ flex: 1 }}>
            <Text style={styles.refText}><Text style={{ fontWeight: "800" }}>{r.type}</Text> · {r.title}{r.pages?.length ? ` · p. ${r.pages[0]}–${r.pages[r.pages.length - 1]}` : ""}</Text>
            <Text style={styles.refMeta}>Source : DGSCGC, {r.title}{STATUS_LABEL[r.status] ? ` · ${STATUS_LABEL[r.status]}` : ""}</Text>
          </View>
          <Icon name="open-in-new" size={18} color={colors.muted} />
        </Pressable>
      ))}
    </View>
  );
}

export default function CourseScreen() {
  const { id, path } = useLocalSearchParams<{ id: string; path?: string }>();
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const styles = useStyles();
  const { colors } = useTheme();
  const course = useQuery({ queryKey: ["content", "courses", id], queryFn: () => api<ContentItem>(`/content/courses/${id}`) });
  const questions = useQuery({ queryKey: ["content", "questions", id], queryFn: () => api<ContentItem[]>(`/content/questions?parent_id=${id}`) });
  const c = course.data;
  const n = questions.data?.filter((q) => q.published).length ?? 0;
  const crumbs = c?.breadcrumb?.map((b) => b.title).join(" · ");

  return (
    <View style={styles.root} testID="course-screen">
      <ScreenHeader title={c?.title ?? "Cours"} subtitle={crumbs} onBack={() => (router.canGoBack() ? router.back() : router.replace("/(tabs)"))} />
      <ScrollView contentContainerStyle={{ padding: spacing.lg, paddingBottom: spacing.xl }}>
        <Container style={{ gap: spacing.lg }}>
          <StateView loading={course.isLoading} error={course.error} onRetry={course.refetch} />
          {c ? (
            <>
              {c.videos?.length ? <CourseVideos videos={c.videos} /> : null}
              {c.status === "a_completer" ? (
                <View style={styles.todo} testID="course-todo">
                  <Icon name="progress-pencil" size={22} color={colors.warning} />
                  <Text style={styles.todoText}>Contenu à compléter : la structure et les références officielles de ce cours sont prêtes, le cours et son QCM seront rédigés à partir de ces documents.</Text>
                </View>
              ) : null}
              {c.link_of ? (
                <View style={styles.linked} testID="course-linked"><Icon name="link-variant" size={18} color={colors.brandSecondary} />
                  <Text style={styles.linkedText}>{`Cours partagé${c.linked_title ? ` : contenu du cours « ${c.linked_title} »` : ""}. Le valider une fois le valide partout où il apparaît.`}</Text></View>
              ) : null}
              {c.level ? <Text style={styles.levelTag}>Niveau · {c.level}</Text> : null}
              {c.description ? <View style={styles.intro}><Text style={styles.introText}>{c.description}</Text></View> : null}
              {c.schema?.etapes?.length ? <SchemaView schema={c.schema} source={c.schemas?.length ? null : c.source_doc} onPractice={() => router.push(`/manoeuvre/${id}?i=main`)} /> : null}
              {c.schemas?.map((sc, i, all) => <SchemaView key={i} index={i} schema={sc} source={i === all.length - 1 ? c.source_doc : null} onPractice={() => router.push(`/manoeuvre/${id}?i=${i}`)} />)}
              {c.pages?.length ? <OfficialPages pages={c.pages} code={c.code} dir={c.pages_dir} source={c.source_doc} /> : null}
              {c.extra_pages?.length ? (
                <OfficialPages pages={[...new Set(c.extra_pages.map((p) => p.page))]} dir={c.extra_pages[0].dir} title="Logigramme officiel" testID="logigramme-pages"
                  source={`DGSCGC, ${c.extra_pages[0].title}`} />
              ) : null}
              {c.content ? <CourseBody text={c.content} /> : c.status === "a_completer" ? null : <StateView empty emptyText="Le contenu de ce cours n’a pas encore été rédigé." />}
              {c.source_doc ? <SourceNote text={c.source_doc} code={c.code} testID="course-source" /> : null}
              {c.references?.length ? <References refs={c.references} /> : null}
              {c.source?.startsWith("CAT-") ? (
                <View style={styles.partner} testID="course-partner">
                  <Text style={styles.partnerLabel}>Partenariat</Text>
                </View>
              ) : null}
            </>
          ) : null}
        </Container>
      </ScrollView>
      {c ? (
        <View style={[styles.cta, { paddingBottom: insets.bottom + spacing.lg }]}>
          <Container>
            <Button
              testID="course-start-quiz-button"
              label={n ? "Passer au QCM" : c.status === "a_completer" ? "QCM bientôt disponible" : "Aucun QCM disponible"}
              disabled={!n}
              variant="secondary"
              keepCase
              icon="pencil-box-multiple"
              onPress={() => router.push(path ? `/quiz/path?course=${id}` : `/quiz/${id}`)}
            />
          </Container>
        </View>
      ) : null}
    </View>
  );
}

const useStyles = makeStyles((colors) => ({
  todo: { flexDirection: "row", gap: spacing.sm, alignItems: "flex-start", padding: spacing.md, borderRadius: radius.md, backgroundColor: colors.warningSoft },
  todoText: { flex: 1, fontFamily: fonts.text, fontSize: 14, lineHeight: 20, color: colors.onSurface },
  linked: { flexDirection: "row", gap: spacing.sm, alignItems: "center", padding: spacing.md, borderRadius: radius.md, backgroundColor: colors.brandTertiary },
  linkedText: { flex: 1, fontFamily: fonts.text, fontSize: 13, fontWeight: "700", color: colors.onSurface },
  levelTag: { alignSelf: "flex-start", fontFamily: fonts.text, fontWeight: "800", fontSize: 12, color: colors.onBrandSecondary, backgroundColor: colors.brandSecondary, paddingHorizontal: spacing.md, paddingVertical: 4, borderRadius: radius.pill, overflow: "hidden" },
  partner: { minHeight: 48, justifyContent: "center", paddingHorizontal: spacing.lg, borderRadius: radius.md, borderWidth: 1, borderStyle: "dashed", borderColor: colors.border },
  partnerLabel: { fontFamily: fonts.text, fontWeight: "800", fontSize: 12, color: colors.muted, textTransform: "uppercase", letterSpacing: 1 },
  refs: { gap: spacing.sm, padding: spacing.lg, borderRadius: radius.md, backgroundColor: colors.surfaceSecondary },
  refsTitle: { fontFamily: fonts.display, fontWeight: "700", fontSize: 17, color: colors.onSurface },
  refRow: { flexDirection: "row", alignItems: "center", gap: spacing.sm, minHeight: 48, paddingVertical: spacing.xs },
  refText: { fontFamily: fonts.text, fontSize: 14, lineHeight: 20, color: colors.brandPrimary },
  refMeta: { fontFamily: fonts.text, fontSize: 12, color: colors.onSurfaceSecondary },
  root: { flex: 1, backgroundColor: colors.surface },
  intro: { padding: spacing.lg, borderRadius: radius.md, backgroundColor: colors.brandTertiary, borderLeftWidth: 4, borderLeftColor: colors.brandPrimary },
  introText: { fontFamily: fonts.text, fontWeight: "700", fontSize: 15, lineHeight: 22, color: colors.onBrandTertiary },
  h: { fontFamily: fonts.display, fontWeight: "600", fontSize: 21, color: colors.brandPrimary, marginTop: spacing.sm },
  h2: { fontFamily: fonts.display, fontWeight: "600", fontSize: 17, color: colors.brandPrimary, marginTop: spacing.sm },
  p: { fontFamily: fonts.text, fontSize: 16, lineHeight: 25, color: colors.onSurfaceSecondary },
  bulletRow: { flexDirection: "row", gap: spacing.md, alignItems: "flex-start" },
  dot: { width: 8, height: 8, borderRadius: 4, backgroundColor: colors.brandSecondary, marginTop: 9 },
  table: { borderWidth: 1, borderColor: colors.borderStrong, borderRadius: radius.sm, overflow: "hidden" },
  tr: { flexDirection: "row", borderTopWidth: 1, borderTopColor: colors.border },
  th: { backgroundColor: colors.brandPrimary, borderTopWidth: 0 },
  trAlt: { backgroundColor: colors.surfaceSecondary },
  td: { width: 140, padding: spacing.sm, fontFamily: fonts.text, fontSize: 13, lineHeight: 18, color: colors.onSurface },
  thText: { color: colors.onBrandPrimary, fontWeight: "800" },
  cta: { paddingHorizontal: spacing.lg, paddingTop: spacing.md, borderTopWidth: 1, borderTopColor: colors.border, backgroundColor: colors.surface },
}));
