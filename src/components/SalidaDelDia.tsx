"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { createPortal } from "react-dom";
import Stamp from "./Stamp";
import { createClient } from "@/lib/supabase/client";
import { initialsOf, localDay, stampColor } from "@/lib/format";
import type { Profile, WorkSession } from "@/lib/types";

type ClienteBreve = { id: string; name: string };

/** Lo que se puede haber estado haciendo, con su icono para reconocerlo rápido. */
const TAREAS = [
  { key: "Idear", icono: "💡" },
  { key: "Grabar", icono: "🎥" },
  { key: "Editar", icono: "✂️" },
  { key: "Programar", icono: "📅" },
  { key: "Report", icono: "📊" },
  { key: "Reunión", icono: "💬" },
  { key: "Otros", icono: "•" },
];

/** Los ratos que se apuntan de verdad; el resto, a mano. */
const RATOS = [15, 30, 45, 60, 90, 120, 180, 240];

type Linea = {
  id: string;
  clientId: string;
  fase: string;
  minutos: number;
  /** Medido por el cronómetro (no se toca) o apuntado a mano al salir. */
  medido: boolean;
  /** Si ya está en la base de datos: cuándo empieza y cuánto duraba. */
  guardada?: { inicio: string; minutos: number };
};

type Aviso = { id: string; clientId: string | null; texto: string };

/** Lo que está escrito y todavía no se ha guardado, de un día concreto. */
type Borrador = {
  nuevas: Linea[];
  cambios: Record<string, number>;
  quitadas: string[];
  avisos: Aviso[];
};

const claveBorrador = (persona: string, dia: string) => `parte:${persona}:${dia}`;

function leerBorrador(clave: string): Borrador | null {
  try {
    const crudo = localStorage.getItem(clave);
    return crudo ? (JSON.parse(crudo) as Borrador) : null;
  } catch {
    return null;
  }
}

function escribirBorrador(clave: string, b: Borrador | null) {
  try {
    if (b) localStorage.setItem(clave, JSON.stringify(b));
    else localStorage.removeItem(clave);
  } catch {
    // Sin almacenamiento no hay borrador, pero el parte funciona igual.
  }
}

/** Las cero horas de un día «2026-12-22», en la hora de quien lo mira. */
function inicioDe(dia: string): Date {
  const [a, m, d] = dia.split("-").map(Number);
  return new Date(a, m - 1, d);
}

/**
 * Dónde se coloca un rato apuntado a mano. Lo que cuenta es el día y la
 * duración, así que nunca puede empezar el día de antes: diez horas apuntadas
 * a las nueve de la mañana caían en ayer y desaparecían de hoy.
 */
function tramoDe(dia: string, minutos: number): { ini: Date; fin: Date } {
  const cero = inicioDe(dia).getTime();
  const esHoy = dia === localDay(new Date().toISOString());
  const ini = new Date(
    esHoy
      ? Math.max(cero, Date.now() - minutos * 60000)
      : cero + Math.max(0, Math.min(9 * 60, 24 * 60 - minutos)) * 60000,
  );
  return { ini, fin: new Date(ini.getTime() + minutos * 60000) };
}

type Props = {
  me: Profile;
  clients: ClienteBreve[];
  onConfirmar: (dia: string, minutos: number) => void;
  onCancelar: () => void;
};

function reloj(min: number): string {
  const m = Math.round(min);
  if (m < 60) return `${m} min`;
  const h = Math.floor(m / 60);
  const r = m % 60;
  return r === 0 ? `${h} h` : `${h} h ${r} min`;
}

/**
 * El parte del día, al terminar la jornada.
 * ---------------------------------------------------------------------------
 * Se responde a una sola pregunta —qué has hecho hoy— en tres gestos: eliges
 * la tarea, marcas los clientes y das el rato. Lo que ya estaba cronometrado
 * aparece solo. Cada línea se puede tocar o quitar, también después de guardada
 * y también las de otro día. Lo que se deja a medias se queda como borrador en
 * este navegador, para que un corte no se lleve lo escrito.
 */
export default function SalidaDelDia({ me, clients, onConfirmar, onCancelar }: Props) {
  const supabase = useMemo(() => createClient(), []);
  const [hoy] = useState(() => localDay(new Date().toISOString()));
  const [dia, setDia] = useState(hoy);
  const [lineas, setLineas] = useState<Linea[]>([]);
  /** Las que ya estaban guardadas y se han quitado: se borran al guardar. */
  const [quitadas, setQuitadas] = useState<string[]>([]);
  /** De qué día es lo que hay en pantalla; vacío mientras carga o si falla. */
  const [cargado, setCargado] = useState("");
  const [recuperado, setRecuperado] = useState(false);
  const [sinHoras, setSinHoras] = useState(false);
  const [cargando, setCargando] = useState(true);
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busca, setBusca] = useState("");

  const [fase, setFase] = useState("Editar");
  const [elegidos, setElegidos] = useState<string[]>([]);
  const [minutos, setMinutos] = useState(60);

  // Lo que queda a medias. No es una tarea: es el recado que uno se deja a sí
  // mismo y al equipo para que mañana nadie empiece a ciegas.
  const [avisos, setAvisos] = useState<Aviso[]>([]);
  const [avisoTexto, setAvisoTexto] = useState("");
  const [avisoCliente, setAvisoCliente] = useState("");

  const nombreDe = useMemo(
    () => Object.fromEntries(clients.map((c) => [c.id, c.name])),
    [clients],
  );

  const cargar = useCallback(async () => {
    setCargando(true);
    setCargado("");
    setError(null);
    setSinHoras(false);
    const desde = inicioDe(dia);
    const hasta = inicioDe(dia);
    hasta.setDate(hasta.getDate() + 1);
    const { data, error: fallo } = await supabase
      .from("work_sessions")
      .select("*")
      .eq("profile_id", me.id)
      .gte("started_at", desde.toISOString())
      .lt("started_at", hasta.toISOString())
      .order("started_at");
    if (fallo || !data) {
      setLineas([]);
      setCargando(false);
      setError("No se ha podido leer lo que ya tenías apuntado.");
      return;
    }

    const borrador = leerBorrador(claveBorrador(me.id, dia));
    const ahora = Date.now();
    const guardadas = (data as WorkSession[]).map((s): Linea => {
      const fin = s.ended_at ? new Date(s.ended_at).getTime() : ahora;
      const min = Math.max(0, Math.round((fin - new Date(s.started_at).getTime()) / 60000));
      return {
        id: s.id,
        clientId: s.client_id,
        fase: s.column_label || "Otros",
        minutos: borrador?.cambios[s.id] ?? min,
        medido: !!s.card_id || !s.ended_at,
        guardada: { inicio: s.started_at, minutos: min },
      };
    });
    const ids = new Set(guardadas.map((l) => l.id));
    // Un borrador cuya línea ya está guardada es de un guardado que sí llegó.
    const nuevas = (borrador?.nuevas ?? []).filter((l) => !ids.has(l.id));
    const fuera = (borrador?.quitadas ?? []).filter((id) => ids.has(id));

    setLineas([...guardadas.filter((l) => !fuera.includes(l.id)), ...nuevas]);
    setQuitadas(fuera);
    setAvisos(borrador?.avisos ?? []);
    setRecuperado(!!borrador);
    setCargado(dia);
    setCargando(false);
  }, [supabase, me.id, dia]);

  useEffect(() => {
    void cargar();
  }, [cargar]);

  // Cada cambio sin guardar se queda en el navegador hasta que se guarda.
  useEffect(() => {
    if (cargado !== dia) return;
    const nuevas = lineas.filter((l) => !l.guardada);
    const cambios = Object.fromEntries(
      lineas
        .filter((l) => l.guardada && !l.medido && l.guardada.minutos !== l.minutos)
        .map((l) => [l.id, l.minutos]),
    );
    const hay =
      nuevas.length + quitadas.length + avisos.length + Object.keys(cambios).length > 0;
    escribirBorrador(
      claveBorrador(me.id, dia),
      hay ? { nuevas, cambios, quitadas, avisos } : null,
    );
  }, [cargado, dia, me.id, lineas, quitadas, avisos]);

  function descartar() {
    escribirBorrador(claveBorrador(me.id, dia), null);
    void cargar();
  }

  function quitar(l: Linea) {
    setLineas((prev) => prev.filter((x) => x.id !== l.id));
    if (l.guardada) setQuitadas((prev) => [...prev, l.id]);
  }

  /** Lo elegido abajo que aún no se ha pulsado «Añadir»: también se guarda. */
  const pendiente = minutos > 0 ? elegidos.length * minutos : 0;
  const total = lineas.reduce((a, l) => a + l.minutos, 0) + pendiente;

  const visibles = useMemo(() => {
    const q = busca.trim().toLowerCase();
    return q ? clients.filter((c) => c.name.toLowerCase().includes(q)) : clients;
  }, [clients, busca]);

  function alternar(clientId: string) {
    setElegidos((prev) =>
      prev.includes(clientId) ? prev.filter((x) => x !== clientId) : [...prev, clientId],
    );
  }

  /** La lista con lo elegido abajo ya dentro. */
  function conLoElegido(): Linea[] {
    if (minutos <= 0) return lineas;
    let siguiente = [...lineas];
    for (const clientId of elegidos) {
      const ya = siguiente.find((l) => l.clientId === clientId && l.fase === fase && !l.medido);
      siguiente = ya
        ? siguiente.map((l) => (l === ya ? { ...l, minutos: l.minutos + minutos } : l))
        : [...siguiente, { id: crypto.randomUUID(), clientId, fase, minutos, medido: false }];
    }
    return siguiente;
  }

  function añadir() {
    if (elegidos.length === 0 || minutos <= 0) return;
    setLineas(conLoElegido());
    setElegidos([]);
    setBusca("");
  }

  function añadirAviso() {
    const t = avisoTexto.trim();
    if (!t) return;
    setAvisos((prev) => [
      ...prev,
      { id: crypto.randomUUID(), clientId: avisoCliente || null, texto: t },
    ]);
    setAvisoTexto("");
  }

  /**
   * Lo apuntado a mano se guarda como un tramo cerrado más, para que los
   * informes de tiempo salgan de un único sitio y no haya dos verdades.
   *
   * Cada línea lleva su identificador desde que se crea: si se corta la red a
   * medias y se vuelve a pulsar, se escribe encima y no se duplica nada.
   */
  async function confirmar() {
    if (guardando || cargado !== dia) return;
    // Lo elegido o escrito sin pulsar «Añadir» o «Apuntar» también cuenta.
    const todas = conLoElegido();
    const recado = avisoTexto.trim();
    const todosLosAvisos: Aviso[] = recado
      ? [...avisos, { id: crypto.randomUUID(), clientId: avisoCliente || null, texto: recado }]
      : avisos;
    setLineas(todas);
    setElegidos([]);
    setAvisos(todosLosAvisos);
    setAvisoTexto("");
    setError(null);

    if (todas.length === 0 && !sinHoras) {
      setSinHoras(true);
      setError("No has apuntado ninguna hora. Si es así, vuelve a pulsar para guardar igualmente.");
      return;
    }

    setGuardando(true);
    const fallido = (que: string) => {
      setGuardando(false);
      setError(`${que} No se ha perdido nada: vuelve a pulsar Guardar.`);
    };

    const nuevas = todas.filter((l) => !l.guardada && l.minutos > 0);
    if (nuevas.length > 0) {
      const { error: fallo } = await supabase.from("work_sessions").upsert(
        nuevas.map((l) => {
          const { ini, fin } = tramoDe(dia, l.minutos);
          return {
            id: l.id,
            card_id: null,
            client_id: l.clientId,
            column_key: "",
            column_label: l.fase,
            profile_id: me.id,
            started_at: ini.toISOString(),
            ended_at: fin.toISOString(),
          };
        }),
      );
      if (fallo) return fallido("No se han podido guardar las horas.");
    }

    for (const l of todas) {
      if (!l.guardada || l.medido || l.guardada.minutos === l.minutos) continue;
      const fin = new Date(new Date(l.guardada.inicio).getTime() + l.minutos * 60000);
      const { error: fallo } = await supabase
        .from("work_sessions")
        .update({ ended_at: fin.toISOString() })
        .eq("id", l.id);
      if (fallo) return fallido("No se han podido guardar los cambios.");
    }

    if (quitadas.length > 0) {
      const { error: fallo } = await supabase.from("work_sessions").delete().in("id", quitadas);
      if (fallo) return fallido("No se han podido quitar las líneas borradas.");
    }

    // Los avisos se guardan aunque no haya horas apuntadas: alguien puede
    // cerrar el día sin repartir tiempo pero con cosas a medias.
    if (todosLosAvisos.length > 0) {
      const { error: fallo } = await supabase.from("daily_notes").upsert(
        todosLosAvisos.map((a) => ({
          id: a.id,
          profile_id: me.id,
          client_id: a.clientId,
          text: a.texto,
          day: dia,
        })),
        { onConflict: "id", ignoreDuplicates: true },
      );
      if (fallo) return fallido("Las horas se han guardado, pero los avisos no.");
    }

    // Se deja de escribir el borrador antes de borrarlo, o volvería a salir.
    setCargado("");
    escribirBorrador(claveBorrador(me.id, dia), null);
    setGuardando(false);
    onConfirmar(
      dia,
      todas.reduce((a, l) => a + l.minutos, 0),
    );
  }

  const iconoDe = (f: string) => TAREAS.find((t) => t.key === f)?.icono ?? "•";

  return createPortal(
    <div className="parte" role="dialog" aria-label="Parte del día">
      <div className="parte__caja">
        <header className="parte__cab">
          <div>
            <h2 className="parte__titulo">{dia === hoy ? "¿Qué has hecho hoy?" : "¿Qué hiciste ese día?"}</h2>
            <p className="parte__sub">
              Lo que ya tenías guardado sale en la lista y lo puedes corregir o quitar.
            </p>
            <label className="parte__dia">
              Día
              <input
                className="input-inline"
                type="date"
                value={dia}
                max={hoy}
                disabled={guardando}
                onChange={(e) => {
                  if (e.target.value && e.target.value <= hoy) setDia(e.target.value);
                }}
              />
              {dia !== hoy && (
                <button type="button" className="btn btn--ghost" onClick={() => setDia(hoy)}>
                  Volver a hoy
                </button>
              )}
            </label>
          </div>
          <button type="button" className="parte__cerrar" onClick={onCancelar} aria-label="Cerrar">
            ✕
          </button>
        </header>

        <div className="parte__cuerpo">
          {recuperado && !cargando && (
            <div className="notice parte__recuperado">
              <span>Hay cosas que dejaste sin guardar. Pulsa Guardar para que cuenten.</span>
              <button type="button" className="btn btn--ghost" onClick={descartar}>
                Descartarlas
              </button>
            </div>
          )}

          {/* ------------------------------------------------- lo ya apuntado */}
          <div className="parte__lista">
            {cargando && <p className="parte__vacio">Mirando lo apuntado…</p>}

            {!cargando && cargado === dia && lineas.length === 0 && (
              <p className="parte__vacio">
                Todavía no has apuntado nada. Añade abajo lo que hayas hecho — aunque sea
                aproximado, vale.
              </p>
            )}

            {lineas.map((l) => (
              <div key={l.id} className={l.medido ? "parte__linea is-medida" : "parte__linea"}>
                <span className="parte__icono" aria-hidden>
                  {iconoDe(l.fase)}
                </span>
                <span className="parte__que">
                  <b>{l.fase}</b>
                  <span className="parte__de">
                    <Stamp
                      label={initialsOf(nombreDe[l.clientId] ?? "?")}
                      color={stampColor(l.clientId)}
                    />
                    {nombreDe[l.clientId] ?? "Cliente"}
                  </span>
                </span>

                {l.medido ? (
                  <span className="parte__rato" title="Medido con el cronómetro">
                    {reloj(l.minutos)}
                    <small>cronómetro</small>
                  </span>
                ) : (
                  <span className="parte__ajuste">
                    <button
                      type="button"
                      onClick={() =>
                        setLineas((prev) =>
                          prev.map((x) =>
                            x.id === l.id ? { ...x, minutos: Math.max(15, x.minutos - 15) } : x,
                          ),
                        )
                      }
                      aria-label="Quitar 15 minutos"
                    >
                      −
                    </button>
                    <b>
                      {reloj(l.minutos)}
                      {!l.guardada && <small className="parte__sin">sin guardar</small>}
                    </b>
                    <button
                      type="button"
                      onClick={() =>
                        setLineas((prev) =>
                          prev.map((x) => (x.id === l.id ? { ...x, minutos: x.minutos + 15 } : x)),
                        )
                      }
                      aria-label="Añadir 15 minutos"
                    >
                      +
                    </button>
                  </span>
                )}

                {!l.medido && (
                  <button
                    type="button"
                    className="parte__quitar"
                    onClick={() => quitar(l)}
                    aria-label="Quitar esta línea"
                  >
                    ✕
                  </button>
                )}
              </div>
            ))}
          </div>

          {/* ------------------------------------------------------ añadir más */}
          <div className="parte__nuevo">
            <div className="parte__paso">
              <span className="parte__num">1</span>
              <div className="parte__tareas">
                {TAREAS.map((t) => (
                  <button
                    key={t.key}
                    type="button"
                    className={fase === t.key ? "parte__tarea is-on" : "parte__tarea"}
                    onClick={() => setFase(t.key)}
                  >
                    <span aria-hidden>{t.icono}</span>
                    {t.key}
                  </button>
                ))}
              </div>
            </div>

            <div className="parte__paso">
              <span className="parte__num">2</span>
              <div className="parte__clientes-caja">
                <input
                  className="input-inline parte__busca"
                  placeholder="Busca un cliente…"
                  value={busca}
                  onChange={(e) => setBusca(e.target.value)}
                />
                <div className="parte__clientes">
                  {visibles.map((c) => (
                    <button
                      key={c.id}
                      type="button"
                      className={elegidos.includes(c.id) ? "parte__chip is-on" : "parte__chip"}
                      onClick={() => alternar(c.id)}
                    >
                      {c.name}
                    </button>
                  ))}
                  {visibles.length === 0 && <span className="parte__vacio">Nada con ese nombre.</span>}
                </div>
              </div>
            </div>

            <div className="parte__paso">
              <span className="parte__num">3</span>
              <div className="parte__ratos">
                {RATOS.map((m) => (
                  <button
                    key={m}
                    type="button"
                    className={minutos === m ? "parte__rato-op is-on" : "parte__rato-op"}
                    onClick={() => setMinutos(m)}
                  >
                    {reloj(m)}
                  </button>
                ))}
                <input
                  className="input-inline parte__otro"
                  type="number"
                  min={5}
                  step={5}
                  value={minutos}
                  onChange={(e) => setMinutos(Number(e.target.value) || 0)}
                  aria-label="Otro rato en minutos"
                />
              </div>
            </div>

            <button
              type="button"
              className="btn btn--primary parte__add"
              onClick={añadir}
              disabled={elegidos.length === 0 || minutos <= 0}
            >
              {elegidos.length === 0
                ? "Marca al menos un cliente"
                : `Añadir ${fase.toLowerCase()} · ${reloj(minutos)} · ${
                    elegidos.length === 1
                      ? (nombreDe[elegidos[0]] ?? "1 cliente")
                      : `${elegidos.length} clientes`
                  }`}
            </button>
          </div>

          {/* Paso final: lo que queda a medias. Opcional, pero es lo que hace
              que mañana el equipo sepa por dónde iba cada uno. */}
          <div className="parte__medias">
            <div className="parte__paso-cab">
              <span className="parte__num">4</span>
              <div>
                <h3 className="parte__paso-tit">¿Algo se ha quedado a medias?</h3>
                <p className="parte__paso-sub">
                  Opcional. Lo que escribas aquí lo ve todo el equipo mañana, con tu nombre y el
                  cliente, para que nadie empiece a ciegas.
                </p>
              </div>
            </div>

            {avisos.length > 0 && (
              <ul className="parte__avisos">
                {avisos.map((a) => (
                  <li key={a.id} className="parte__aviso">
                    {a.clientId && (
                      <span className="parte__aviso-cliente">{nombreDe[a.clientId]}</span>
                    )}
                    <span className="parte__aviso-texto">{a.texto}</span>
                    <button
                      type="button"
                      className="checklist__remove"
                      onClick={() => setAvisos((prev) => prev.filter((x) => x.id !== a.id))}
                      aria-label="Quitar este aviso"
                    >
                      ✕
                    </button>
                  </li>
                ))}
              </ul>
            )}

            <div className="parte__aviso-nuevo">
              <select
                className="input-inline"
                value={avisoCliente}
                onChange={(e) => setAvisoCliente(e.target.value)}
                aria-label="De qué cliente"
              >
                <option value="">Sin cliente</option>
                {clients.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </select>
              <input
                className="input-inline parte__aviso-campo"
                placeholder="El montaje está a medio exportar, falta que Aina apruebe el guion…"
                value={avisoTexto}
                onChange={(e) => setAvisoTexto(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") {
                    e.preventDefault();
                    añadirAviso();
                  }
                }}
              />
              <button
                type="button"
                className="btn"
                onClick={añadirAviso}
                disabled={!avisoTexto.trim()}
              >
                Apuntar
              </button>
            </div>
          </div>

        </div>

        {error && (
          <div className="notice notice--error parte__error" role="alert">
            <span>{error}</span>
            {!cargando && cargado !== dia && (
              <button type="button" className="btn" onClick={() => void cargar()}>
                Reintentar
              </button>
            )}
          </div>
        )}

        <footer className="parte__pie">
          <span className="parte__total">
            {dia === hoy ? "Total de hoy" : "Total del día"} <b>{reloj(total)}</b>
          </span>
          <div className="parte__botones">
            <button type="button" className="btn btn--ghost" onClick={onCancelar}>
              Cancelar
            </button>
            <button
              type="button"
              className="btn btn--primary"
              onClick={() => void confirmar()}
              disabled={guardando || cargando || cargado !== dia}
            >
              {guardando
                ? "Guardando…"
                : dia === hoy
                  ? "Guardar y cerrar la jornada"
                  : "Guardar ese día"}
            </button>
          </div>
        </footer>
      </div>
    </div>,
    document.body,
  );
}
