"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { createClient } from "@/lib/supabase/client";
import { formatTime, localDay } from "@/lib/format";
import SalidaDelDia from "./SalidaDelDia";
import type { Profile, Punch, PunchKind, WorkSession } from "@/lib/types";

/** Estado en el que está la jornada de hoy, según el último fichaje. */
type Estado = "fuera" | "dentro" | "pausa";

/**
 * Ya no se ficha la entrada: la jornada está abierta hasta que alguien la
 * cierra. El estado solo dice si hoy ya se ha dado por terminada.
 */
function estadoDe(punches: Punch[]): Estado {
  return punches.some((p) => p.kind === "salida") ? "fuera" : "dentro";
}

function comoReloj(minutos: number): string {
  return `${Math.floor(minutos / 60)}h ${String(minutos % 60).padStart(2, "0")}m`;
}

/** Los últimos seis meses, para elegir de cuál se descargan las horas. */
function ultimosMeses(): { salto: number; texto: string }[] {
  const hoy = new Date();
  return Array.from({ length: 6 }, (_, i) => {
    const d = new Date(hoy.getFullYear(), hoy.getMonth() - i, 1);
    return {
      salto: i,
      texto: `${d.toLocaleDateString("es-ES", { month: "long" })} ${d.getFullYear()}`,
    };
  });
}

const ETIQUETA: Record<Estado, string> = {
  fuera: "Cerrada",
  dentro: "Abierta",
  pausa: "En pausa",
};

type Props = {
  me: Profile;
  profiles: Profile[];
  /** Para poder repartir la jornada entre clientes al salir. */
  clients: { id: string; name: string }[];
};

export default function Fichaje({ me, profiles, clients }: Props) {
  const supabase = useMemo(() => createClient(), []);
  const profileId = me.id;
  const [punches, setPunches] = useState<Punch[]>([]);
  const [exportando, setExportando] = useState(false);
  const [despidiendo, setDespidiendo] = useState(false);
  const [minutosDelDia, setMinutosDelDia] = useState(0);
  const [busy, setBusy] = useState<PunchKind | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [guardado, setGuardado] = useState<string | null>(null);
  const [mes, setMes] = useState(0);
  // El día se vuelve a mirar cada poco: con la pestaña abierta de un día para
  // otro, se quedaba con la jornada de ayer ya cerrada y sus horas.
  const [dia, setDia] = useState(() => localDay(new Date().toISOString()));

  useEffect(() => {
    const mirar = () => setDia(localDay(new Date().toISOString()));
    const reloj = setInterval(mirar, 60_000);
    document.addEventListener("visibilitychange", mirar);
    return () => {
      clearInterval(reloj);
      document.removeEventListener("visibilitychange", mirar);
    };
  }, []);

  const cargar = useCallback(async () => {
    const { data } = await supabase
      .from("time_punches")
      .select("*")
      .eq("profile_id", profileId)
      .gte("at", new Date(`${dia}T00:00:00`).toISOString())
      .order("at");
    if (data) setPunches(data as Punch[]);
  }, [supabase, profileId, dia]);

  useEffect(() => {
    void cargar();
  }, [cargar]);

  /** Lo que llevas apuntado hoy, que es lo que de verdad cuenta la jornada. */
  const cargarHoras = useCallback(async () => {
    const { data } = await supabase
      .from("work_sessions")
      .select("started_at, ended_at")
      .eq("profile_id", profileId)
      .gte("started_at", new Date(`${dia}T00:00:00`).toISOString());
    if (!data) return;
    const total = data.reduce((a, s) => {
      const ini = new Date(s.started_at as string).getTime();
      const fin = s.ended_at ? new Date(s.ended_at as string).getTime() : Date.now();
      return a + Math.max(0, (fin - ini) / 60000);
    }, 0);
    setMinutosDelDia(Math.round(total));
  }, [supabase, profileId, dia]);

  useEffect(() => {
    void cargarHoras();
  }, [cargarHoras]);

  const estado = estadoDe(punches);

  async function fichar(kind: PunchKind) {
    setBusy(kind);
    setError(null);
    const { data, error } = await supabase
      .from("time_punches")
      .insert({ profile_id: profileId, kind })
      .select("*")
      .single();
    setBusy(null);
    if (error || !data) {
      setError("Las horas están guardadas, pero no se ha marcado la jornada como cerrada.");
      return;
    }
    setPunches((prev) => [...prev, data as Punch]);
  }

  /**
   * Vuelca a Excel las horas apuntadas de un mes: las tuyas, o las de todo el
   * equipo si eres administrador. Salen de los partes y no de los fichajes,
   * porque la entrada ya no se ficha y con solo la salida daban cero horas.
   */
  async function exportar() {
    setExportando(true);
    setError(null);
    try {
      const hoy = new Date();
      const desde = new Date(hoy.getFullYear(), hoy.getMonth() - mes, 1);
      const hasta = new Date(hoy.getFullYear(), hoy.getMonth() - mes + 1, 1);
      const [horas, todos] = await Promise.all([
        supabase
          .from("work_sessions")
          .select("*")
          .gte("started_at", desde.toISOString())
          .lt("started_at", hasta.toISOString())
          .order("started_at"),
        // Todos los clientes, también los que ya no salen en el listado.
        supabase.from("clients").select("id, name"),
      ]);
      if (horas.error || todos.error) throw horas.error ?? todos.error;
      const { exportarTiempos } = await import("@/lib/excel/tiempos");
      await exportarTiempos({
        sessions: (horas.data ?? []) as WorkSession[],
        clientNames: Object.fromEntries((todos.data ?? []).map((c) => [c.id, c.name])),
        profileById: Object.fromEntries(profiles.map((p) => [p.id, p])),
        periodo: "mes",
        textoPeriodo: ultimosMeses()[mes].texto,
        desde,
        hasta,
        ahora: Date.now(),
        generadoPor: me.full_name,
      });
    } catch (e) {
      console.error("No se ha podido hacer el Excel:", e);
      setError("No se ha podido descargar el Excel. Recarga la página y vuelve a probar.");
    } finally {
      setExportando(false);
    }
  }

  const minutos = minutosDelDia;
  const ultimo = punches.at(-1);

  return (
    <section className="punch" aria-label="Fichaje">
      {despidiendo && (
        <SalidaDelDia
          me={me}
          clients={clients}
          onCancelar={() => setDespidiendo(false)}
          onConfirmar={async (diaGuardado, total) => {
            setDespidiendo(false);
            const [a, m, d] = diaGuardado.split("-");
            setGuardado(`Guardado: ${comoReloj(total)} el ${d}/${m}/${a}`);
            // Completar un día pasado no cierra la jornada de hoy.
            if (diaGuardado === localDay(new Date().toISOString())) await fichar("salida");
            await cargarHoras();
          }}
        />
      )}

      <div className="rail__section-label" style={{ padding: "0 0 0.35rem" }}>
        <span>Jornada</span>
        <span className={`punch__state punch__state--${estado}`}>{ETIQUETA[estado]}</span>
      </div>

      {error && <div className="notice notice--error punch__error">{error}</div>}
      {guardado && <div className="notice notice--ok punch__error">{guardado}</div>}

      <button
        type="button"
        className="btn btn--primary punch__salir"
        disabled={busy !== null}
        onClick={() => {
          setGuardado(null);
          setError(null);
          setDespidiendo(true);
        }}
      >
        {busy ? "…" : "Terminar la jornada"}
      </button>

      <div className="punch__foot">
        <span>
          Hoy <b>{comoReloj(minutos)}</b>
        </span>
        {ultimo && <span>salida · {formatTime(ultimo.at)}</span>}
      </div>

      <select
        className="input-inline punch__mes"
        value={mes}
        onChange={(e) => setMes(Number(e.target.value))}
        aria-label="De qué mes se descargan las horas"
      >
        {ultimosMeses().map((m) => (
          <option key={m.salto} value={m.salto}>
            {m.texto}
          </option>
        ))}
      </select>
      <button
        type="button"
        className="btn btn--ghost punch__export"
        onClick={() => void exportar()}
        disabled={exportando}
        title="Descarga las horas de ese mes en Excel"
      >
        {exportando ? "Preparando…" : "Descargar horas en Excel"}
      </button>
    </section>
  );
}
