import { provideHttpClient, withInterceptors } from '@angular/common/http';
import { ApplicationConfig, inject, LOCALE_ID, provideAppInitializer, provideBrowserGlobalErrorListeners } from '@angular/core';
import { MatIconRegistry } from '@angular/material/icon';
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
    provideAppInitializer(() => {
      inject(MatIconRegistry).setDefaultFontSetClass('material-icons-outlined'); // → icônes « outlined » installées avec npm
      return inject(AuthService).verifierSession(); // → vérifie la session au démarrage
    }),
  ],
};
