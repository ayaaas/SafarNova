import { provideHttpClient, withInterceptors } from '@angular/common/http';
import { ApplicationConfig, inject, LOCALE_ID, provideAppInitializer, provideBrowserGlobalErrorListeners } from '@angular/core';
import { MatIconRegistry } from '@angular/material/icon';
import { MAT_RIPPLE_GLOBAL_OPTIONS } from '@angular/material/core';
import { MAT_TABS_CONFIG } from '@angular/material/tabs';
import { provideRouter, withComponentInputBinding } from '@angular/router';
import { routes } from './app.routes';
import { authInterceptor } from './core/auth.interceptor';
import { AuthService } from './core/auth.service';

export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    provideRouter(routes, withComponentInputBinding()), // → l'id de l'URL arrive dans un input() du composant
    provideHttpClient(withInterceptors([authInterceptor])), // → jeton JWT ajouté à chaque appel de l'API
    { provide: LOCALE_ID, useValue: 'fr' }, // → pipes de date et de nombre en français
    { provide: MAT_TABS_CONFIG, useValue: { stretchTabs: false } }, // → onglets alignés à gauche, à la largeur de leur texte
    { provide: MAT_RIPPLE_GLOBAL_OPTIONS, useValue: { disabled: true } }, // → pas d'onde colorée au clic sur les boutons
    provideAppInitializer(() => {
      inject(MatIconRegistry).setDefaultFontSetClass('material-icons-outlined'); // → icônes « outlined » installées avec npm
      return inject(AuthService).verifierSession(); // → vérifie la session au démarrage
    }),
  ],
};
