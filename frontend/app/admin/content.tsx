import { useLocalSearchParams, useRouter } from "expo-router";
import { ScrollView, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { Kind } from "@/src/api";
import { AdminContentList } from "@/src/components/admin-content-list";
import { Container, ScreenHeader } from "@/src/components/ui";
import { KIND_LABELS } from "@/src/constants";
import { makeStyles, spacing } from "@/src/theme";

export default function AdminContent() {
  const { kind, parent_id, title } = useLocalSearchParams<{ kind: Kind; parent_id?: string; title?: string }>();
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const styles = useStyles();
  return (
    <View style={styles.root}>
      <ScreenHeader title={KIND_LABELS[kind]?.many ?? "Contenus"} subtitle={title} onBack={() => (router.canGoBack() ? router.back() : router.replace("/admin"))} />
      <ScrollView contentContainerStyle={{ padding: spacing.lg, paddingBottom: insets.bottom + spacing.xl }}>
        <Container>
          <AdminContentList kind={kind} parentId={parent_id} />
        </Container>
      </ScrollView>
    </View>
  );
}

const useStyles = makeStyles((colors) => ({ root: { flex: 1, backgroundColor: colors.surfaceSecondary } }));
