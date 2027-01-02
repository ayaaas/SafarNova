import { DatePipe } from '@angular/common';
import { Component, computed, effect, ElementRef, inject, input, OnInit, signal, untracked, viewChild } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatProgressBarModule } from '@angular/material/progress-bar';
import { Router } from '@angular/router';
import { Observable } from 'rxjs';
import { messageErreur } from '../../core/erreurs';
import { ecrire, lire } from '../../core/stockage';
import { ActionEnAttente, ChatService, MessageChat, ReponseChat, ResumeConversation } from '../../services/chat.service';
import { CAPACITES_ASSISTANT, EXEMPLES_ASSISTANT } from '../../shared/assistant';
import { DESTINATIONS, statut } from '../../shared/libelles';
import { FondDessinsComponent } from '../../shared/fond-dessins';
import { BoutonPanneau } from '../../shared/bouton-panneau';
import { PhotoHeroComponent } from '../../shared/photo-hero';
import { photosCarrousel, VILLES } from '../../shared/photos';
import { SourceComponent } from '../../shared/source';
import { TexteRiche } from '../../shared/texte-riche';
import { CarteItineraire } from './carte-itineraire';
import { PanneauDroit } from './panneau-droit';

const OUTILS: Partial<Record<string, string>> = {
  rechercher_offres: "Recherche d'offres",
  consulter_voyages: 'Lecture de vos dossiers',
  gerer_reservation: 'Réservation',
  enregistrer_voyage: 'Enregistrement du programme',
  consulter_guides: 'Guides de voyage',
  suggerer_destinations: 'Suggestion de destinations',
  expliquer_conditions: 'Conditions de l’agence',
  generer_itineraire: "Création de l'itinéraire",
  modifier_itineraire: "Modification de l'itinéraire",
  calculer_budget_voyage: 'Calcul du budget',
  calculer_frais_annulation: "Calcul des frais d'annulation",
  serveur_mcp: 'Service de réservation',
};

/** Assistant conversationnel. L'adresse garde la conversation ouverte : /assistant?conversation=4 */
@Component({
  selector: 'app-assistant',
  imports: [DatePipe, FormsModule, MatButtonModule, MatIconModule, MatProgressBarModule, SourceComponent, CarteItineraire, PhotoHeroComponent, FondDessinsComponent,
    BoutonPanneau, PanneauDroit, TexteRiche],
  templateUrl: './assistant.html',
  styleUrl: './assistant.scss',
})
export class Assistant implements OnInit {
  private chat = inject(ChatService);
  private router = inject(Router);

  conversation = input<string>(); // → paramètre de l'adresse (withComponentInputBinding)

  protected conversations = signal<ResumeConversation[]>([]);
  protected courante = signal<number | null>(null);
  protected messages = signal<MessageChat[]>([]);
  protected action = signal<ActionEnAttente | null>(null);
  protected chargement = signal(false);
  protected attente = signal(false); // → l'assistant prépare sa réponse
  protected erreur = signal<string | null>(null);
  protected listeOuverte = signal(false); // → sur téléphone
  protected listeReduite = signal(lire('sn.conversations.reduites') === 'oui'); // → grand écran : liste repliée, choix gardé d'une visite à l'autre
  protected saisie = signal('');
  protected peutEnvoyer = computed(() => !!this.saisie().trim() && !this.attente() && !this.chargement());

  protected coteReduit = signal(lire('sn.cote.reduit') === 'oui'); // → grand écran : colonne de droite masquée, choix gardé aussi

  protected replierListe(reduite: boolean): void {
    this.listeReduite.set(reduite);
    ecrire('sn.conversations.reduites', reduite ? 'oui' : null);
  }

  protected replierCote(reduit: boolean): void {
    this.coteReduit.set(reduit);
    ecrire('sn.cote.reduit', reduit ? 'oui' : null);
  }

  protected statut = statut;
  protected exemples = EXEMPLES_ASSISTANT;
  protected capacites = CAPACITES_ASSISTANT;

  // Photos : l'accueil montre les six destinations ; la colonne de droite suit la destination du dernier itinéraire
  protected photosAccueil = photosCarrousel(VILLES, 8, 3);
  protected destinationEnCours = computed(() => [...this.messages()].reverse().find((m) => m.itineraire)?.itineraire?.destination ?? null);
  protected photosCote = computed(() => photosCarrousel(this.destinationEnCours() ? [this.destinationEnCours()!] : VILLES, 8));
  protected nomDestination = computed(() => {
    const d = this.destinationEnCours();
    return d ? (DESTINATIONS[d] ?? d) : 'Six destinations';
  });

  private fil = viewChild<ElementRef<HTMLElement>>('fil');
  private ouverture = 0; // → une réponse tardive ne doit pas s'afficher dans une autre conversation

  constructor() {
    effect(() => {
      const id = Number(this.conversation()) || null;
      untracked(() => {
        if (id !== this.courante()) this.ouvrir(id);
      });
    });
    effect(() => {
      this.messages();
      this.action();
      this.attente();
      const fil = this.fil()?.nativeElement;
      if (fil && this.messages().length) setTimeout(() => fil.scrollTo({ top: fil.scrollHeight })); // → l'accueil reste en haut
    });
  }

  ngOnInit(): void {
    this.rafraichirListe();
    // → question venue du bouton flottant ou du tableau de bord : envoyée dans une nouvelle conversation
    const question = (history.state as { question?: string } | null)?.question;
    if (question && !this.conversation()) {
      history.replaceState({ ...history.state, question: null }, ''); // → pas renvoyée si la page est rechargée
      this.envoyer(question);
    }
  }

  protected aller(id: number | null): void {
    this.listeOuverte.set(false);
    this.router.navigate(['/assistant'], { queryParams: id ? { conversation: id } : {} });
  }

  protected touche(evenement: Event): void {
    const clavier = evenement as KeyboardEvent;
    if (clavier.shiftKey || clavier.isComposing) return; // → Maj + Entrée : nouvelle ligne
    clavier.preventDefault();
    this.envoyer();
  }

  protected envoyer(texte = this.saisie()): void {
    const message = texte.trim();
    if (!message || this.attente() || this.chargement()) return;
    this.saisie.set('');
    this.echanger(message, this.chat.envoyer(message, this.courante()), () => this.saisie.set(message));
  }

  protected decider(decision: 'confirmer' | 'refuser'): void {
    const action = this.action();
    const id = this.courante();
    if (!action || id === null || this.attente()) return;
    this.echanger(decision === 'confirmer' ? 'Je confirme.' : 'Je refuse.', this.chat.decider(id, action.id, decision), () => this.ouvrir(id, true));
  }

  protected libelleOutil(outil: string): string {
    return OUTILS[outil] ?? outil;
  }

  private echanger(question: string, appel: Observable<ReponseChat>, apresEchec: () => void): void {
    const ouverture = this.ouverture;
    const action = this.action();
    this.erreur.set(null);
    this.attente.set(true);
    this.action.set(null);
    this.messages.update((m) => [...m, { role: 'utilisateur', contenu: question, sources: [], outils_appeles: [], itineraire: null }]);
    appel.subscribe({
      next: (reponse) => {
        this.rafraichirListe();
        if (ouverture !== this.ouverture) return;
        this.attente.set(false);
        this.messages.update((m) => [...m, { ...reponse, role: 'assistant', contenu: reponse.reponse }]);
        this.action.set(reponse.action_en_attente);
        if (this.courante() === null) {
          this.courante.set(reponse.conversation_id);
          this.router.navigate(['/assistant'], { queryParams: { conversation: reponse.conversation_id }, replaceUrl: true });
        }
      },
      error: (e) => {
        if (ouverture !== this.ouverture) return;
        this.attente.set(false);
        this.messages.update((m) => m.slice(0, -1)); // → l'échange raté n'est pas gardé par le serveur
        this.action.set(action);
        apresEchec();
        this.erreur.set(messageErreur(e));
      },
    });
  }

  private ouvrir(id: number | null, garderErreur = false): void {
    const ouverture = ++this.ouverture;
    this.courante.set(id);
    this.attente.set(false);
    if (!garderErreur) {
      this.messages.set([]);
      this.action.set(null);
      this.erreur.set(null);
    }
    this.chargement.set(id !== null);
    if (id === null) return;
    this.chat.obtenir(id).subscribe({
      next: (conversation) => {
        if (ouverture !== this.ouverture) return;
        this.messages.set(conversation.messages);
        this.action.set(conversation.action_en_attente);
        this.chargement.set(false);
      },
      error: (e) => {
        if (ouverture !== this.ouverture) return;
        this.erreur.set(messageErreur(e));
        this.chargement.set(false);
      },
    });
  }

  private rafraichirListe(): void {
    this.chat.lister().subscribe({ next: (liste) => this.conversations.set(liste), error: () => undefined });
  }
}
