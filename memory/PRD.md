# Un Binôme Indissociable — PRD

## Original problem statement
Free training/revision app (French) for civil security actors (SPP, SPV, UIISC/RIISC, secouristes, santé, sauveteurs, civils). Navy + red identity, Duolingo-inspired playful/professional UI, responsive. Pages: public home, auth, dashboard, profile, specialty library, specialty page, themes/chapters, course, QCM with correction, results/stats, admin. Hierarchy Spécialité → Thème → Chapitre → Sous-chapitre → Cours → Exercices. Initial specialties: SUAP, INCENDIE, SECOURS ROUTIER, FEUX DE FORÊT. Architecture ready for Supabase later; no fake data.

## User choices
- Built-in backend (FastAPI + MongoDB + JWT), migratable to Supabase later (collections named like future tables)
- Admin seeded by email from backend/.env (admin@binome-indissociable.fr)
- Only 4 empty specialties seeded; content entered via admin
- Predefined icon avatars

## Implemented (2026-12-09)
- Backend: JWT auth (bcrypt), profile (pseudo/statut/avatar), generic content tree CRUD with publish/unpublish, specialty tree, server-side QCM attempts (multi-correct, immediate correction + explanation, mistakes logged, score), stats/streak/history/mistakes, admin users & overview
- Frontend (Expo Router): landing, login/register, tabs (Accueil, Spécialités, Stats, Profil; NativeTabs on iOS 26+), specialty, theme (chapters/sub-chapters/courses), course reader, QCM, results, admin (dashboard, content drill-down, editor with answers)
- Tested: backend 16/16, all frontend flows pass (iteration_1)

## Backlog
- P1: password reset, user deletion/role management in admin, cascade cleanup of attempts on course delete, hide content under unpublished parents
- P1: Supabase migration (auth, DB, storage)
- P2 (future): flammes & gouttes d'eau, cartes RETEX, clans, duels, échanges de cartes, notifications, import PDF + IA, image upload for specialties
