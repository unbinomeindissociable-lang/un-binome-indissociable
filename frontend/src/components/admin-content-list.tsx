import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "expo-router";
import { useState } from "react";
import { Pressable, Switch, Text, View } from "react-native";

import { api, ContentItem, Kind } from "@/src/api";
import { Badge, Button, Icon, StateView } from "@/src/components/ui";
import { CHILD_KIND, KIND_LABELS } from "@/src/constants";
import { fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";

export function AdminContentList({ kind, parentId }: { kind: Kind; parentId?: string }) {
  const router = useRouter();
  const qc = useQueryClient();
  const { colors } = useTheme();
  const styles = useStyles();
  const [err, setErr] = useState<string | null>(null);
  const path = parentId ? `/content/${kind}?parent_id=${parentId}` : `/content/${kind}`;
  const q = useQuery({ queryKey: ["admin", "content", kind, parentId ?? "root"], queryFn: () => api<ContentItem[]>(path) });
  const child = CHILD_KIND[kind];

  const toggle = async (item: ContentItem, v: boolean) => {
    setErr(null);
    try {
      await api(`/admin/content/${kind}/${item.id}/publish?published=${v}`, { method: "PATCH" });
      await qc.invalidateQueries();
    } catch (e) {
      setErr((e as Error).message);
    }
  };

  const addParams = `kind=${kind}${parentId ? `&parent_id=${parentId}` : ""}`;

  return (
    <View style={{ gap: spacing.md }} testID={`admin-list-${kind}`}>
      <Button label={`Ajouter : ${KIND_LABELS[kind].one}`} icon="plus" variant="secondary" onPress={() => router.push(`/admin/edit?${addParams}`)} testID="admin-add-button" />
      {err ? <Text style={styles.err}>{err}</Text> : null}
      <StateView loading={q.isLoading} error={q.error} onRetry={q.refetch} empty={!!q.data && q.data.length === 0} emptyText={`Aucun élément (${KIND_LABELS[kind].many.toLowerCase()}) pour l’instant.`} />
      {(q.data ?? []).map((it) => {
        const label = kind === "questions" ? it.prompt : it.title;
        return (
          <View key={it.id} style={styles.row} testID={`admin-item-${it.id}`}>
            <Pressable
              style={{ flex: 1, gap: 4 }}
              testID={`admin-item-open-${it.id}`}
              onPress={() =>
                child
                  ? router.push(`/admin/content?kind=${child}&parent_id=${it.id}&title=${encodeURIComponent(label ?? "")}`)
                  : router.push(`/admin/edit?kind=${kind}&id=${it.id}`)
              }
            >
              <Text style={styles.title} numberOfLines={2}>{label}</Text>
              <View style={{ flexDirection: "row", gap: spacing.sm, flexWrap: "wrap" }}>
                <Badge label={it.published ? "Publié" : "Brouillon"} tone={it.published ? "success" : "muted"} />
                {child ? <Badge label={`${it.children_count ?? 0} ${(it.children_count ?? 0) > 1 ? KIND_LABELS[child].many.toLowerCase() : KIND_LABELS[child].one.toLowerCase()}`} /> : null}
                {kind === "questions" ? <Badge label={`${it.options?.filter((o) => o.correct).length ?? 0} bonne(s) réponse(s)`} tone="brand" /> : null}
              </View>
            </Pressable>
            <Switch
              testID={`admin-publish-switch-${it.id}`}
              value={it.published}
              onValueChange={(v) => toggle(it, v)}
              trackColor={{ true: colors.success, false: colors.borderStrong }}
              thumbColor={colors.surface}
            />
            <Pressable testID={`admin-edit-${it.id}`} onPress={() => router.push(`/admin/edit?kind=${kind}&id=${it.id}`)} style={styles.edit} hitSlop={6}>
              <Icon name="pencil" size={20} color={colors.brandPrimary} />
            </Pressable>
          </View>
        );
      })}
    </View>
  );
}

const useStyles = makeStyles((colors) => ({
  row: { flexDirection: "row", alignItems: "center", gap: spacing.md, padding: spacing.lg, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surface },
  title: { fontFamily: fonts.text, fontWeight: "800", fontSize: 15, color: colors.onSurface },
  edit: { width: 44, height: 44, borderRadius: 22, backgroundColor: colors.brandTertiary, alignItems: "center", justifyContent: "center" },
  err: { fontFamily: fonts.text, fontWeight: "700", color: colors.error },
}));
