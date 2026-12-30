import { useState } from "react";
import { Modal, ScrollView, Text, View } from "react-native";

import { Button, Icon } from "@/src/components/ui";
import { fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";

export const DISCLAIMER = "Cette application ne remplace pas une formation officielle (secourisme, incendie, secours routier, feux de forêt) : elle sert uniquement d’aide à la révision.";

/** Pop-up shown at every app launch; the learner must accept it to continue. */
export function LegalGate() {
  const styles = useStyles();
  const { colors } = useTheme();
  const [open, setOpen] = useState(true);
  return (
    <Modal visible={open} transparent animationType="fade" onRequestClose={() => undefined}>
      <View style={styles.backdrop}>
        <View style={styles.card} testID="legal-modal">
          <Icon name="alert-decagram" size={44} color={colors.brandSecondary} />
          <Text style={styles.title}>Mentions légales</Text>
          <ScrollView style={{ maxHeight: 260 }} contentContainerStyle={{ gap: spacing.sm }}>
            <Text style={styles.strong}>{DISCLAIMER}</Text>
            <Text style={styles.text}>
              Seule une formation dispensée par un organisme habilité (PSC, PSE 1, PSE 2) permet d’acquérir et de valider les gestes de secours.
              Les contenus sont issus des référentiels techniques nationaux (DGSCGC), cités sur chaque cours. En cas d’urgence, appelez le 15, le 18 ou le 112.
            </Text>
          </ScrollView>
          <Button label="J’ai compris et j’accepte" onPress={() => setOpen(false)} testID="legal-accept-button" style={{ alignSelf: "stretch" }} />
        </View>
      </View>
    </Modal>
  );
}

/** Always-visible reminder banner. */
export function DisclaimerBanner({ testID }: { testID?: string }) {
  const styles = useStyles();
  const { colors } = useTheme();
  return (
    <View style={styles.banner} testID={testID}>
      <Icon name="information" size={20} color={colors.warning} />
      <Text style={styles.bannerText}>{DISCLAIMER}</Text>
    </View>
  );
}

const useStyles = makeStyles((colors) => ({
  backdrop: { flex: 1, backgroundColor: colors.scrim, alignItems: "center", justifyContent: "center", padding: spacing.lg },
  card: { width: "100%", maxWidth: 460, alignItems: "center", gap: spacing.md, padding: spacing.xl, borderRadius: radius.lg, backgroundColor: colors.surface },
  title: { fontFamily: fonts.display, fontWeight: "700", fontSize: 22, color: colors.onSurface },
  strong: { fontFamily: fonts.text, fontWeight: "800", fontSize: 16, lineHeight: 22, textAlign: "center", color: colors.onSurface },
  text: { fontFamily: fonts.text, fontSize: 14, lineHeight: 20, textAlign: "center", color: colors.onSurfaceSecondary },
  banner: { flexDirection: "row", gap: spacing.sm, alignItems: "center", padding: spacing.md, borderRadius: radius.md, borderWidth: 2, borderColor: colors.warning, backgroundColor: colors.warningSoft },
  bannerText: { flex: 1, fontFamily: fonts.text, fontWeight: "700", fontSize: 13, lineHeight: 18, color: colors.onSurface },
}));
