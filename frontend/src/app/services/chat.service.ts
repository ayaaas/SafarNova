import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { CONFIG } from '../core/config';
import { Itineraire, Source, Voyage } from '../core/modeles';

export interface OutilAppele {
  outil: string;
  statut: string; // → succes | erreur | en_attente | refuse
  resume: string;
}

export interface ActionEnAttente {
  id: string;
  outil: string;
  resume: string;
}

export interface ReponseChat {
  conversation_id: number;
  reponse: string;
  sources: Source[];
  outils_appeles: OutilAppele[];
  itineraire: Itineraire | null;
  action_en_attente: ActionEnAttente | null;
}

export interface MessageChat {
  role: 'utilisateur' | 'assistant';
  contenu: string;
  sources: Source[];
  outils_appeles: OutilAppele[];
  itineraire: Itineraire | null;
}

export interface ResumeConversation {
  id: number;
  titre: string;
  cree_le: string;
}

export interface Conversation extends ResumeConversation {
  messages: MessageChat[];
  action_en_attente: ActionEnAttente | null;
}

/** Assistant : messages, confirmation des actions et conversations du voyageur connecté. */
@Injectable({ providedIn: 'root' })
export class ChatService {
  private http = inject(HttpClient);

  envoyer(message: string, conversationId: number | null): Observable<ReponseChat> {
    return this.http.post<ReponseChat>(`${CONFIG.apiUrl}/chat`, { message, conversation_id: conversationId });
  }

  decider(conversationId: number, actionId: string, decision: 'confirmer' | 'refuser'): Observable<ReponseChat> {
    return this.http.post<ReponseChat>(`${CONFIG.apiUrl}/chat/confirmer`, { conversation_id: conversationId, action_id: actionId, decision });
  }

  lister(): Observable<ResumeConversation[]> {
    return this.http.get<ResumeConversation[]>(`${CONFIG.apiUrl}/conversations`);
  }

  obtenir(id: number): Observable<Conversation> {
    return this.http.get<Conversation>(`${CONFIG.apiUrl}/conversations/${id}`);
  }

  enregistrerItineraire(voyageId: number, itineraire: Itineraire): Observable<Voyage> {
    return this.http.put<Voyage>(`${CONFIG.apiUrl}/voyages/${voyageId}/itineraire`, itineraire);
  }
}
