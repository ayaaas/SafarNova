import { BreakpointObserver } from '@angular/cdk/layout';
import { Component, computed, inject } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatListModule } from '@angular/material/list';
import { MatSidenavModule } from '@angular/material/sidenav';
import { MatToolbarModule } from '@angular/material/toolbar';
import { MatTooltipModule } from '@angular/material/tooltip';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { map } from 'rxjs';
import { AuthService } from '../../core/auth.service';
import { CONFIG } from '../../core/config';
import { Role } from '../../core/modeles';
import { ROLES } from '../../shared/libelles';

interface EntreeMenu {
  libelle: string;
  icone: string;
  lien: string;
  roles: Role[];
}

/** Menu par rôle. À l'intégration, décommenter les entrées des écrans de B. */
const MENU: EntreeMenu[] = [
  { libelle: 'Mes voyages', icone: 'luggage', lien: '/voyages', roles: ['voyageur'] },
  { libelle: 'Dossiers voyageurs', icone: 'folder_shared', lien: '/voyages', roles: ['conseiller'] },
  // { libelle: 'Assistant', icone: 'forum', lien: '/assistant', roles: ['voyageur'] },
  // { libelle: 'Offres', icone: 'travel_explore', lien: '/offres', roles: ['voyageur', 'conseiller'] },
  // { libelle: 'Préférences', icone: 'tune', lien: '/preferences', roles: ['voyageur'] },
  // { libelle: 'Espace conseiller', icone: 'support_agent', lien: '/conseiller', roles: ['conseiller'] },
  { libelle: 'Documents', icone: 'library_books', lien: '/admin/documents', roles: ['admin'] },
  { libelle: 'Comptes', icone: 'manage_accounts', lien: '/admin/comptes', roles: ['admin'] },
  { libelle: "Journal de l'agent", icone: 'receipt_long', lien: '/admin/journal', roles: ['admin'] },
];

@Component({
  selector: 'app-shell',
  imports: [MatToolbarModule, MatSidenavModule, MatListModule, MatIconModule, MatButtonModule, MatTooltipModule, RouterOutlet, RouterLink, RouterLinkActive],
  templateUrl: './shell.html',
  styleUrl: './shell.scss',
})
export class Shell {
  protected auth = inject(AuthService);
  protected mocks = CONFIG.useMocks;
  protected roles = ROLES;
  protected mobile = toSignal(inject(BreakpointObserver).observe('(max-width: 860px)').pipe(map((r) => r.matches)), { initialValue: false });
  protected menu = computed(() => MENU.filter((e) => this.auth.aLeRole(...e.roles)));
  protected initiales = computed(() =>
    (this.auth.utilisateur()?.nom ?? '?').split(' ').map((m) => m[0]).slice(0, 2).join('').toUpperCase(),
  );
}
