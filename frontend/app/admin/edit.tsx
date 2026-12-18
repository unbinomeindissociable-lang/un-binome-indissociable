import { useQueryClient } from "@tanstack/react-query";
import { useLocalSearchParams, useRouter } from "expo-router";
import { useEffect, useState } from "react";
import { ActivityIndicator, Pressable, Switch, Text, View } from "react-native";
import { KeyboardAwareScrollView } from "react-native-keyboard-controller";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api, ContentItem, Kind, Option } from "@/src/api";
import { Field, FormError } from "@/src/components/field";
import { Button, Container, Icon, ScreenHeader } from "@/src/components/ui";
import { KIND_LABELS } from "@/src/constants";
import { fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";

export default function AdminEdit() {
  const { kind, id, parent_id } = useLocalSearchParams<{ kind: Kind; id?: string; parent_id?: string }>();
  const router = useRouter();
  const qc = useQueryClient();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const styles = useStyles();
  const [loading, setLoading] = useState(!!id);
  const [f, setF] = useState<Partial<ContentItem>>({ title: "", description: "", code: "", image_url: "", content: "", source_doc: "", prompt: "", explanation: "", order: 0, published: false });
  const [options, setOptions] = useState<Option[]>([{ text: "", correct: true }, { text: "", correct: false }]);
  const [orderText, setOrderText] = useState("0");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [confirmDel, setConfirmDel] = useState(false);

  useEffect(() => {
    if (!id) return;
    api<ContentItem>(`/content/${kind}/${id}`)
      .then((d) => {
        setF(d);
        setOrderText(String(d.order ?? 0));
        if (d.options?.length) setOptions(d.options);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [id, kind]);

  const set = (k: keyof ContentItem) => (v: string) => setF((s) => ({ ...s, [k]: v }));
  const close = () => (router.canGoBack() ? router.back() : router.replace("/admin"));
  const isQ = kind === "questions";

  const save = async () => {
    setError(null);
    const body = {
      title: f.title, description: f.description, code: f.code || null, image_url: f.image_url || null, content: f.content, source_doc: f.source_doc || null,
      prompt: f.prompt, explanation: f.explanation, order: parseInt(orderText, 10) || 0, published: !!f.published,
      options: isQ ? options.filter((o) => o.text.trim()).map((o) => ({ text: o.text.trim(), correct: o.correct })) : undefined,
      parent_id: parent_id ?? f.parent_id,
    };
    setBusy(true);
    try {
      await api(id ? `/admin/content/${kind}/${id}` : `/admin/content/${kind}`, { method: id ? "PUT" : "POST", body });
      await qc.invalidateQueries();
      close();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const remove = async () => {
    if (!confirmDel) return setConfirmDel(true);
    setBusy(true);
    try {
      await api(`/admin/content/${kind}/${id}`, { method: "DELETE" });
      await qc.invalidateQueries();
      close();
    } catch (e) {
      setError((e as Error).message);
      setConfirmDel(false);
    } finally {
      setBusy(false);
    }
  };

  return (
    <View style={styles.root} testID="admin-edit-screen">
      <ScreenHeader title={`${id ? "Modifier" : "Nouveau·elle"} : ${KIND_LABELS[kind]?.one ?? ""}`} onBack={close} />
      {loading ? (
        <ActivityIndicator style={{ marginTop: spacing.xxl }} color={colors.brandPrimary} />
      ) : (
        <KeyboardAwareScrollView bottomOffset={24} keyboardShouldPersistTaps="handled" contentContainerStyle={{ padding: spacing.lg, paddingBottom: insets.bottom + spacing.xl }}>
          <Container style={{ gap: spacing.lg }}>
            {isQ ? (
              <>
                <Field label="Intitulé de la question" multiline value={f.prompt ?? ""} onChangeText={set("prompt")} testID="edit-prompt-input" placeholder="Ex : Quelle est la fréquence respiratoire normale d’un adulte ?" />
                <Text style={styles.label}>Réponses (cochez la ou les bonnes réponses)</Text>
                {options.map((o, i) => (
                  <View key={i} style={styles.optRow}>
                    <Pressable
                      testID={`edit-option-correct-${i}`}
                      onPress={() => setOptions((os) => os.map((x, k) => (k === i ? { ...x, correct: !x.correct } : x)))}
                      style={[styles.check, o.correct && { backgroundColor: colors.success, borderColor: colors.success }]}
                    >
                      {o.correct ? <Icon name="check" size={18} color={colors.onSuccess} /> : null}
                    </Pressable>
                    <View style={{ flex: 1 }}>
                      <Field label={`Réponse ${i + 1}`} value={o.text} onChangeText={(t) => setOptions((os) => os.map((x, k) => (k === i ? { ...x, text: t } : x)))} testID={`edit-option-text-${i}`} />
                    </View>
                    {options.length > 2 ? (
                      <Pressable testID={`edit-option-remove-${i}`} onPress={() => setOptions((os) => os.filter((_, k) => k !== i))} style={styles.rm} hitSlop={6}>
                        <Icon name="delete-outline" size={22} color={colors.error} />
                      </Pressable>
                    ) : null}
                  </View>
                ))}
                {options.length < 8 ? <Button label="Ajouter une réponse" variant="outline" icon="plus" onPress={() => setOptions((os) => [...os, { text: "", correct: false }])} testID="edit-add-option" /> : null}
                <Field label="Explication (affichée après la réponse)" multiline value={f.explanation ?? ""} onChangeText={set("explanation")} testID="edit-explanation-input" />
              </>
            ) : (
              <>
                <Field label="Titre" value={f.title ?? ""} onChangeText={set("title")} testID="edit-title-input" />
                <Field label="Description" multiline value={f.description ?? ""} onChangeText={set("description")} testID="edit-description-input" />
                {kind === "specialties" ? (
                  <>
                    <Field label="Code court (ex : SUAP, INC, SR, FDF)" value={f.code ?? ""} onChangeText={set("code")} autoCapitalize="characters" testID="edit-code-input" />
                    <Field label="URL de l’image de couverture (optionnel)" value={f.image_url ?? ""} onChangeText={set("image_url")} autoCapitalize="none" testID="edit-image-input" />
                  </>
                ) : null}
                {kind === "courses" ? (
                  <Field
                    label="Contenu du cours  (# Titre, - puce, une ligne = un paragraphe)"
                    multiline
                    value={f.content ?? ""}
                    onChangeText={set("content")}
                    style={{ minHeight: 240 }}
                    testID="edit-content-input"
                  />
                ) : null}
                {kind === "courses" ? (
                  <Field label="Source (référentiel, édition, auteur)" value={f.source_doc ?? ""} onChangeText={set("source_doc")} testID="edit-source-input" placeholder="Ex : Référentiel technique national…, édition juillet 2026, DGSCGC" />
                ) : null}
              </>
            )}
            <Field label="Ordre d’affichage" value={orderText} onChangeText={setOrderText} keyboardType="number-pad" testID="edit-order-input" />
            <View style={styles.pubRow}>
              <View style={{ flex: 1 }}>
                <Text style={styles.label}>Publié</Text>
                <Text style={styles.hint}>Visible par les utilisateurs lorsqu’il est activé.</Text>
              </View>
              <Switch testID="edit-published-switch" value={!!f.published} onValueChange={(v) => setF((s) => ({ ...s, published: v }))} trackColor={{ true: colors.success, false: colors.borderStrong }} thumbColor={colors.surface} />
            </View>
            <FormError message={error} testID="edit-error" />
            <Button label="Enregistrer" onPress={save} loading={busy} testID="edit-save-button" />
            {id ? (
              <Button label={confirmDel ? "Confirmer la suppression" : "Supprimer"} variant={confirmDel ? "danger" : "outline"} icon="delete-outline" onPress={remove} testID="edit-delete-button" />
            ) : null}
          </Container>
        </KeyboardAwareScrollView>
      )}
    </View>
  );
}

const useStyles = makeStyles((colors) => ({
  root: { flex: 1, backgroundColor: colors.surface },
  label: { fontFamily: fonts.text, fontWeight: "800", fontSize: 13, color: colors.onSurfaceSecondary },
  hint: { fontFamily: fonts.text, fontSize: 12, color: colors.muted },
  optRow: { flexDirection: "row", alignItems: "flex-end", gap: spacing.sm },
  check: { width: 44, height: 52, borderRadius: radius.sm, borderWidth: 2, borderColor: colors.borderStrong, alignItems: "center", justifyContent: "center" },
  rm: { width: 44, height: 52, alignItems: "center", justifyContent: "center" },
  pubRow: { flexDirection: "row", alignItems: "center", gap: spacing.md, padding: spacing.lg, borderRadius: radius.md, backgroundColor: colors.surfaceSecondary },
}));
