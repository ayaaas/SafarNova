import { BreakpointObserver } from '@angular/cdk/layout';
import { Component, computed, inject } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { MatButtonModule } from '@angular/material/button';
import { MatDividerModule } from '@angular/material/divider';
import { MatIconModule } from '@angular/material/icon';
import { MatListModule } from '@angular/material/list';
import { MatMenuModule } from '@angular/material/menu';
import { MatSidenavModule } from '@angular/material/sidenav';
import { MatTooltipModule } from '@angular/material/tooltip';
import { NavigationEnd, Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { filter, map } from 'rxjs';
import { AuthService } from '../../core/auth.service';
import { CONFIG } from '../../core/config';
import { Role } from '../../core/modeles';
import { ROLES } from '../../shared/libelles';
import { Logo } from '../../shared/logo';
import { LanceurAssistant } from '../lanceur-assistant/lanceur-assistant';

interface EntreeMenu {
  libelle: string;
  icone: string;
  lien: string;
  roles: Role[];
}

/** Navigation par rôle (barre du haut sur grand écran, tiroir sur petit écran). Préférences est dans le menu du profil. */
const MENU: EntreeMenu[] = [
  { libelle: 'Mes voyages', icone: 'luggage', lien: '/voyages', roles: ['voyageur'] },
  { libelle: 'Dossiers voyageurs', icone: 'folder_shared', lien: '/voyages', roles: ['conseiller'] },
  { libelle: 'Assistant', icone: 'forum', lien: '/assistant', roles: ['voyageur'] },
  { libelle: 'Réserver', icone: 'travel_explore', lien: '/offres', roles: ['voyageur'] }, // → hébergements, transports et activités de l'agence
  { libelle: 'Catalogue', icone: 'travel_explore', lien: '/offres', roles: ['conseiller'] },
  { libelle: 'Espace conseiller', icone: 'support_agent', lien: '/conseiller', roles: ['conseiller'] },
  { libelle: 'Documents', icone: 'library_books', lien: '/admin/documents', roles: ['admin'] },
  { libelle: 'Comptes', icone: 'manage_accounts', lien: '/admin/comptes', roles: ['admin'] },
  { libelle: "Journal de l'agent", icone: 'receipt_long', lien: '/admin/journal', roles: ['admin'] },
];

@Component({
  selector: 'app-shell',
  imports: [MatSidenavModule, MatListModule, MatIconModule, MatButtonModule, MatMenuModule, MatDividerModule, MatTooltipModule, RouterOutlet, RouterLink, RouterLinkActive,
    LanceurAssistant, Logo],
  templateUrl: './shell.html',
  styleUrl: './shell.scss',
})
export class Shell {
  protected auth = inject(AuthService);
  protected mocks = CONFIG.useMocks;
  protected roles = ROLES;
  protected etroit = toSignal(inject(BreakpointObserver).observe('(max-width: 900px)').pipe(map((r) => r.matches)), { initialValue: false });
  protected menu = computed(() => MENU.filter((e) => this.auth.aLeRole(...e.roles)));
  private url = toSignal(inject(Router).events.pipe(filter((e) => e instanceof NavigationEnd), map((e) => e.urlAfterRedirects)), {
    initialValue: inject(Router).url,
  });
  /** Bouton flottant de l'assistant : pour un voyageur, partout sauf sur l'écran Assistant. */
  protected lanceur = computed(() => this.auth.aLeRole('voyageur') && !this.url().startsWith('/assistant'));
  protected initiales = computed(() =>
    (this.auth.utilisateur()?.nom ?? '?').split(' ').map((m) => m[0]).slice(0, 2).join('').toUpperCase(),
  );
}
