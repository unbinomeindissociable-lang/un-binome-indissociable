import type { IconName } from "@/src/components/ui";
import type { Kind } from "@/src/api";

export const STATUTS: { value: string; label: string }[] = [
  { value: "pompier_pro", label: "Sapeur-pompier professionnel" },
  { value: "pompier_volontaire", label: "Sapeur-pompier volontaire" },
  { value: "uiisc_riisc", label: "UIISC / RIISC" },
  { value: "secouriste", label: "Secouriste" },
  { value: "sante", label: "Personnel de santé" },
  { value: "sauveteur", label: "Sauveteur" },
  { value: "civil", label: "Civil" },
  { value: "autre", label: "Autre" },
];

export const statutLabel = (v?: string) => STATUTS.find((s) => s.value === v)?.label ?? "Autre";

export const AVATARS: IconName[] = [
  "shield-account",
  "fire",
  "fire-truck",
  "ambulance",
  "medical-bag",
  "heart-pulse",
  "lifebuoy",
  "account-hard-hat",
  "pine-tree-fire",
  "car-emergency",
  "star-four-points",
  "trophy",
];

export const specialtyIcon = (code?: string | null): IconName =>
  (({ SUAP: "ambulance", INC: "fire", SR: "car-emergency", FDF: "pine-tree-fire" }) as Record<string, IconName>)[
    (code ?? "").toUpperCase()
  ] ?? "school";

export const KIND_LABELS: Record<Kind, { one: string; many: string }> = {
  specialties: { one: "Spécialité", many: "Spécialités" },
  themes: { one: "Thème", many: "Thèmes" },
  chapters: { one: "Chapitre", many: "Chapitres" },
  subchapters: { one: "Sous-chapitre", many: "Sous-chapitres" },
  courses: { one: "Cours", many: "Cours" },
  questions: { one: "Question", many: "Questions" },
};

export const CHILD_KIND: Partial<Record<Kind, Kind>> = {
  specialties: "themes",
  themes: "chapters",
  chapters: "subchapters",
  subchapters: "courses",
  courses: "questions",
};

export const formatDate = (iso: string) =>
  new Date(iso).toLocaleDateString("fr-FR", { day: "2-digit", month: "short", year: "numeric" });

// User-supplied vehicle illustrations (public assets), matched by file name.
const ASSET_BASE = "https://customer-assets-lxgj4vgw.emergentagent.net/job_binome-securite--3bhlab1p/artifacts/";
export const IMAGES = {
  hero: `${ASSET_BASE}ba270fa10b5c9836_Camion%20de%20pompiers%20au%20coucher%20du%20soleil.png`,
  fpt: `${ASSET_BASE}ebc42691242398e5_Camion%20de%20pompiers%20FPT%20fran%C3%A7ais%20d%C3%A9taill%C3%A9.png`,
  vsavScene: `${ASSET_BASE}79d9679982571ab5_VSAV%20des%20Sapeurs-Pompiers%20au%20Cr%C3%A9puscule.png`,
  vsav: `${ASSET_BASE}e5e152268aea8b57_VSAV%20des%20sapeurs-pompiers%20fran%C3%A7ais.png`,
};
const SPECIALTY_IMAGES: Record<string, string> = { SUAP: IMAGES.vsavScene, INC: IMAGES.hero };
export const specialtyImage = (code?: string | null) => (code ? SPECIALTY_IMAGES[code.toUpperCase()] : undefined);
