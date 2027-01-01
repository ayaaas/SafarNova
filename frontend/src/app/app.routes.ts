import { Routes } from '@angular/router';
import { accueilGuard, inviteGuard, roleGuard } from './core/role.guard';
import { Shell } from './layout/shell/shell';

/**
 * Routes de l'application. Chaque écran est chargé à la demande (loadComponent). Les entrées de menu sont dans shell.ts.
 */
export const routes: Routes = [
  { path: 'connexion', canActivate: [inviteGuard], loadComponent: () => import('./features/connexion/connexion').then((m) => m.Connexion) },
  { path: 'inscription', canActivate: [inviteGuard], loadComponent: () => import('./features/inscription/inscription').then((m) => m.InscriptionVoyageur) },
  {
    path: '',
    component: Shell, // → barre du haut et menu par rôle autour des écrans
    canActivate: [roleGuard()], // → connexion obligatoire
    children: [
      { path: '', pathMatch: 'full', canActivate: [accueilGuard], children: [] },
      { path: 'voyages', canActivate: [roleGuard('voyageur', 'conseiller')], loadComponent: () => import('./features/tableau-de-bord/tableau-de-bord').then((m) => m.TableauDeBord) },
      { path: 'voyages/:id', canActivate: [roleGuard('voyageur', 'conseiller')], loadComponent: () => import('./features/dossier-voyage/dossier-voyage').then((m) => m.DossierVoyage) },
      { path: 'assistant', canActivate: [roleGuard('voyageur')], loadComponent: () => import('./features/assistant/assistant').then((m) => m.Assistant) },
      { path: 'offres', canActivate: [roleGuard('voyageur', 'conseiller')], loadComponent: () => import('./features/offres/offres').then((m) => m.Offres) },
      { path: 'preferences', canActivate: [roleGuard('voyageur')], loadComponent: () => import('./features/preferences/preferences').then((m) => m.Preferences) },
      { path: 'conseiller', canActivate: [roleGuard('conseiller')], loadComponent: () => import('./features/conseiller/conseiller').then((m) => m.Conseiller) },
      { path: 'admin/documents', canActivate: [roleGuard('admin')], loadComponent: () => import('./features/admin-documents/admin-documents').then((m) => m.AdminDocuments) },
      { path: 'admin/comptes', canActivate: [roleGuard('admin')], loadComponent: () => import('./features/admin-comptes/admin-comptes').then((m) => m.AdminComptes) },
      { path: 'admin/journal', canActivate: [roleGuard('admin')], loadComponent: () => import('./features/admin-journal/admin-journal').then((m) => m.AdminJournal) },
    ],
  },
  { path: '**', redirectTo: '' },
];
