import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

export interface Capital {
  codigo_ibge: string;
  nome: string;
  uf: string;
  regiao: string;
}

export interface PrevisaoPayload {
  codigo_ibge: string;
  temp_media_3s: number;
  chuva_media_3s: number;
  semana?: number | null;
  casos_semana_passada?: number | null;
  casos_2_semanas_atras?: number | null;
}

export interface PrevisaoResultado {
  codigo_ibge: string;
  capital: string;
  uf: string;
  semana_referencia: number;
  casos_semana_passada: number;
  casos_2_semanas_atras: number;
  prob_surto: number;
  alerta_surto: boolean;
}

@Injectable({ providedIn: 'root' })
export class PrevisaoService {
  private readonly http = inject(HttpClient);
  private readonly apiUrl = 'http://localhost:8000';

  listarCapitais(): Observable<Capital[]> {
    return this.http.get<Capital[]>(`${this.apiUrl}/capitais`);
  }

  preverSurto(payload: PrevisaoPayload): Observable<PrevisaoResultado> {
    return this.http.post<PrevisaoResultado>(`${this.apiUrl}/prever-surto`, payload);
  }
}
