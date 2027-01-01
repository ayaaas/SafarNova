import { registerLocaleData } from '@angular/common';
import localeFr from '@angular/common/locales/fr';
import { bootstrapApplication } from '@angular/platform-browser';
import { appConfig } from './app/app.config';
import { App } from './app/app';

registerLocaleData(localeFr); // → dates et nombres au format français (« 12 févr. 2027 », « 7 300 »)

bootstrapApplication(App, appConfig).catch((err) => console.error(err));
