import { Image } from "expo-image";
import { LinearGradient } from "expo-linear-gradient";
import { Pressable, Text, View } from "react-native";

import { ContentItem } from "@/src/api";
import { SceneArt } from "@/src/components/illustrations";
import { Icon } from "@/src/components/ui";
import { specialtyIcon, specialtyImage } from "@/src/constants";
import { fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";

export function SpecialtyCard({ item, onPress, progress }: { item: ContentItem; onPress: () => void; progress?: number }) {
  const styles = useStyles();
  const { colors } = useTheme();
  return (
    <Pressable testID={`specialty-card-${item.id}`} onPress={onPress} style={({ pressed }) => [styles.card, pressed && { transform: [{ scale: 0.97 }] }]}>
      {specialtyImage(item.code) ? (
        <Image source={{ uri: specialtyImage(item.code) }} style={styles.abs} contentFit="cover" transition={250} />
      ) : (
        <View style={styles.abs} pointerEvents="none"><SceneArt code={item.code} /></View>
      )}
      <LinearGradient colors={["transparent", colors.scrim]} style={styles.abs} pointerEvents="none" />
      <View style={styles.iconWrap}><Icon name={specialtyIcon(item.code)} size={20} color={colors.onBrandSecondary} /></View>
      <View style={styles.bottom}>
        <Text style={styles.title} numberOfLines={2}>{item.title}</Text>
        <Text style={styles.meta}>
          {item.children_count ?? 0} thème{(item.children_count ?? 0) > 1 ? "s" : ""}
          {progress !== undefined ? `  ·  ${progress}%` : ""}
        </Text>
      </View>
    </Pressable>
  );
}

const useStyles = makeStyles((colors) => ({
  card: { flex: 1, aspectRatio: 0.85, borderRadius: radius.lg, overflow: "hidden", backgroundColor: colors.brandPrimary, borderBottomWidth: 4, borderBottomColor: colors.brandPrimaryDeep },
  abs: { position: "absolute", top: 0, left: 0, right: 0, bottom: 0 },
  iconWrap: { position: "absolute", top: spacing.md, left: spacing.md, width: 36, height: 36, borderRadius: 18, backgroundColor: colors.brandSecondary, alignItems: "center", justifyContent: "center" },
  bottom: { position: "absolute", left: spacing.md, right: spacing.md, bottom: spacing.md },
  title: { fontFamily: fonts.display, fontWeight: "700", fontSize: 18, color: colors.onBrandPrimary },
  meta: { fontFamily: fonts.text, fontWeight: "700", fontSize: 12, color: colors.onBrandPrimary, opacity: 0.85, marginTop: 2 },
}));
