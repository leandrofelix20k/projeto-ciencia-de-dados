import { DecimalPipe } from '@angular/common';
import { Component, OnInit, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import {
  Capital,
  PrevisaoResultado,
  PrevisaoService,
} from './services/previsao.service';

@Component({
  selector: 'app-root',
  imports: [ReactiveFormsModule, DecimalPipe],
  templateUrl: './app.html',
  styleUrl: './app.scss',
})
export class App implements OnInit {
  private readonly fb = inject(FormBuilder);
  private readonly previsaoService = inject(PrevisaoService);

  protected readonly capitais = signal<Capital[]>([]);
  protected readonly resultado = signal<PrevisaoResultado | null>(null);
  protected readonly carregandoCapitais = signal(false);
  protected readonly carregandoPrevisao = signal(false);
  protected readonly erro = signal<string | null>(null);

  protected readonly form = this.fb.group({
    codigo_ibge: ['', Validators.required],
    temp_media_3s: [27.0, [Validators.required, Validators.min(-10), Validators.max(55)]],
    chuva_media_3s: [120.0, [Validators.required, Validators.min(0), Validators.max(2000)]],
    semana: [null as number | null, [Validators.min(1), Validators.max(53)]],
  });

  ngOnInit(): void {
    this.carregandoCapitais.set(true);
    this.previsaoService.listarCapitais().subscribe({
      next: (lista) => {
        this.capitais.set(lista);
        if (lista.length > 0) {
          this.form.patchValue({ codigo_ibge: lista[0].codigo_ibge });
        }
        this.carregandoCapitais.set(false);
      },
      error: () => {
        this.erro.set(
          'Não foi possível conectar à API em http://localhost:8000. Verifique se o FastAPI está rodando.'
        );
        this.carregandoCapitais.set(false);
      },
    });
  }

  protected enviar(): void {
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }

    this.erro.set(null);
    this.carregandoPrevisao.set(true);

    const { codigo_ibge, temp_media_3s, chuva_media_3s, semana } = this.form.getRawValue();

    this.previsaoService
      .preverSurto({
        codigo_ibge: codigo_ibge!,
        temp_media_3s: Number(temp_media_3s),
        chuva_media_3s: Number(chuva_media_3s),
        semana: semana ? Number(semana) : null,
      })
      .subscribe({
        next: (res) => {
          this.resultado.set(res);
          this.carregandoPrevisao.set(false);
        },
        error: (err) => {
          this.erro.set(
            err?.error?.detail ?? 'Erro ao calcular a previsão de surto.'
          );
          this.carregandoPrevisao.set(false);
        },
      });
  }
}
