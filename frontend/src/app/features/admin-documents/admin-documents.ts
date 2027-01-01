import { DatePipe } from '@angular/common';
import { Component, computed, inject, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
import { MatInputModule } from '@angular/material/input';
import { MatProgressBarModule } from '@angular/material/progress-bar';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatSelectModule } from '@angular/material/select';
import { MatSlideToggleModule } from '@angular/material/slide-toggle';
import { MatSnackBar, MatSnackBarModule } from '@angular/material/snack-bar';
import { MatTableModule } from '@angular/material/table';
import { MatTooltipModule } from '@angular/material/tooltip';
import { messageErreur } from '../../core/erreurs';
import { DocumentCorpus } from '../../core/modeles';
import { DocumentsService } from '../../services/documents.service';
import { DESTINATIONS, TYPES_DOC } from '../../shared/libelles';

const FORMATS = ['.pdf', '.docx', '.md', '.txt'];

/** Administration du corpus RAG : import d'un document, version obsolète, réindexation. */
@Component({
  selector: 'app-admin-documents',
  imports: [FormsModule, DatePipe, MatTableModule, MatSlideToggleModule, MatButtonModule, MatIconModule, MatFormFieldModule,
    MatInputModule, MatSelectModule, MatProgressBarModule, MatProgressSpinnerModule, MatSnackBarModule, MatTooltipModule],
  templateUrl: './admin-documents.html',
  styleUrl: './admin-documents.scss',
})
export class AdminDocuments implements OnInit {
  private service = inject(DocumentsService);
  private snackBar = inject(MatSnackBar);

  protected documents = signal<DocumentCorpus[]>([]);
  protected chargement = signal(true);
  protected erreur = signal<string | null>(null);
  protected reindexation = signal(false);
  protected enModification = signal<string | null>(null);

  // Filtres
  protected recherche = signal('');
  protected filtreType = signal('');
  protected afficherObsoletes = signal(true);

  // Formulaire d'import
  protected formulaireOuvert = signal(false);
  protected envoi = signal(false);
  protected erreurImport = signal<string | null>(null);
  protected fichier = signal<File | null>(null);
  protected nouveau = { titre: '', type_doc: 'guide_destination', destination: 'toutes', theme: '', version: 1, date_maj: '', remplace: '' };

  protected types = Object.entries(TYPES_DOC);
  protected destinations = Object.entries(DESTINATIONS);
  protected libellesTypes = TYPES_DOC;
  protected libellesDestinations = DESTINATIONS;
  protected formats = FORMATS.join(', ');
  protected colonnes = ['titre', 'type', 'destination', 'version', 'fragments', 'actif'];

  protected visibles = computed(() => {
    const texte = this.recherche().toLowerCase().trim();
    return this.documents().filter(
      (d) =>
        (!texte || `${d.titre} ${d.document_id} ${d.theme}`.toLowerCase().includes(texte)) &&
        (!this.filtreType() || d.type_doc === this.filtreType()) &&
        (this.afficherObsoletes() || d.actif),
    );
  });
  protected actifs = computed(() => this.documents().filter((d) => d.actif));
  protected totalFragments = computed(() => this.actifs().reduce((n, d) => n + d.nb_fragments, 0));
  protected nbFormats = computed(() => new Set(this.documents().map((d) => d.format)).size);

  ngOnInit(): void {
    this.charger();
  }

  protected charger(): void {
    this.chargement.set(true);
    this.service.lister().subscribe({
      next: (documents) => {
        this.documents.set(documents);
        this.erreur.set(null);
        this.chargement.set(false);
      },
      error: (e) => {
        this.erreur.set(messageErreur(e));
        this.chargement.set(false);
      },
    });
  }

  protected choisirFichier(evenement: Event): void {
    const fichier = (evenement.target as HTMLInputElement).files?.[0] ?? null;
    this.erreurImport.set(null);
    if (fichier && !FORMATS.some((f) => fichier.name.toLowerCase().endsWith(f))) {
      this.erreurImport.set(`Format non pris en charge : utilisez ${this.formats}.`);
      this.fichier.set(null);
      return;
    }
    this.fichier.set(fichier);
    if (fichier && !this.nouveau.titre) this.nouveau.titre = fichier.name.replace(/\.[^.]+$/, '').replace(/[-_]+/g, ' ');
  }

  protected importer(): void {
    const fichier = this.fichier();
    if (!fichier || !this.nouveau.titre.trim() || this.envoi()) return;
    this.envoi.set(true);
    this.erreurImport.set(null);
    this.service
      .importer({ ...this.nouveau, fichier, titre: this.nouveau.titre.trim(), remplace: this.nouveau.remplace || null })
      .subscribe({
        next: (document) => {
          this.snackBar.open(`« ${document.titre} » importé : ${document.nb_fragments} fragments indexés`, 'OK', { duration: 5000 });
          this.envoi.set(false);
          this.formulaireOuvert.set(false);
          this.fichier.set(null);
          this.nouveau = { titre: '', type_doc: 'guide_destination', destination: 'toutes', theme: '', version: 1, date_maj: '', remplace: '' };
          this.charger(); // → l'ancienne version éventuelle apparaît maintenant comme obsolète
        },
        error: (e) => {
          this.erreurImport.set(messageErreur(e));
          this.envoi.set(false);
        },
      });
  }

  protected basculer(document: DocumentCorpus, actif: boolean): void {
    this.enModification.set(document.document_id);
    this.service.modifier(document.document_id, { actif }).subscribe({
      next: (modifie) => {
        this.documents.update((liste) => liste.map((d) => (d.document_id === modifie.document_id ? modifie : d)));
        this.enModification.set(null);
        this.snackBar.open(actif ? `« ${modifie.titre} » réactivé` : `« ${modifie.titre} » marqué obsolète : exclu de la recherche`, 'OK', { duration: 4000 });
      },
      error: (e) => {
        this.enModification.set(null);
        this.snackBar.open(messageErreur(e), 'Fermer', { duration: 6000 });
        this.charger(); // → remet l'interrupteur dans l'état réel
      },
    });
  }

  protected reindexer(): void {
    this.reindexation.set(true);
    this.service.reindexer().subscribe({
      next: (resultat) => {
        this.reindexation.set(false);
        this.snackBar.open(`Réindexation terminée : ${resultat.nb_documents} documents, ${resultat.nb_fragments} fragments`, 'OK', { duration: 6000 });
        this.charger();
      },
      error: (e) => {
        this.reindexation.set(false);
        this.snackBar.open(messageErreur(e), 'Fermer', { duration: 6000 });
      },
    });
  }
}
