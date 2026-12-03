import { Button, Card, EmptyState, ErrorState, Skeleton, StatusBadge, useToast } from "@kobi/ui";

import { api, messageOf } from "../api";
import { useCanAct } from "../components";
import { formatDateTime } from "../format";
import { useResource } from "../hooks";
import type { ArchivedSummary, ImportBatch, ImportConflict } from "../types";

const KIND_LABEL = { preferencia: "Preferência", projeto: "Descrição do projeto" } as const;
const show = (value: unknown) => (value === null || value === undefined || value === "" ? "(vazio)" : typeof value === "string" ? value : JSON.stringify(value));

/** Conhecimento trazido dos projetos anteriores: importações feitas e conflitos que esperam a sua escolha. */
export function ImportsCard() {
  const toast = useToast();
  const canAct = useCanAct();
  const batches = useResource<ImportBatch[]>("/migration/batches");
  const conflicts = useResource<ImportConflict[]>("/migration/conflicts");
  const archived = useResource<ArchivedSummary[]>("/migration/archived");

  const resolve = async (conflict: ImportConflict, choice: "keep" | "incoming") => {
    try {
      await api.post(`/migration/conflicts/${conflict.id}/resolve`, { choice });
      toast.notify(choice === "keep" ? "Mantido o valor atual." : "Aplicado o valor importado.");
      await conflicts.reload();
    } catch (err) {
      toast.notify(messageOf(err), "erro");
    }
  };

  return (
    <Card title="Conhecimento importado" icon="historico">
      {batches.error ? <ErrorState message={batches.error} onRetry={batches.reload} /> : !batches.data ? <Skeleton lines={3} /> : batches.data.length === 0 ? (
        <EmptyState title="Nada importado ainda" icon="historico"
          description="Para trazer a memória e o histórico dos projetos anteriores, rode “kobi importar --detectar” (simulação) e depois com “--aplicar”." />
      ) : (
        <div className="importacoes">
          <ul className="lista-simples">
            {batches.data.map((b) => (
              <li key={b.id}>
                <span>
                  <strong>{b.origin_label}</strong> · {b.report.criados.conversas} conversas, {b.report.criados.mensagens} mensagens,{" "}
                  {b.report.criados.memorias} memórias, {b.report.criados.projetos} projetos
                </span>
                <span className="apoio">{formatDateTime(b.started_at)}</span>
              </li>
            ))}
          </ul>
          {archived.data && archived.data.length > 0 && (
            <p className="apoio">
              Guardados sem destino ainda (preservados para módulos futuros): {archived.data.map((a) => `${a.table} (${a.count})`).join(", ")}.
            </p>
          )}
          <h3 className="importacoes__titulo">Conflitos para você resolver</h3>
          {conflicts.error ? <ErrorState message={conflicts.error} onRetry={conflicts.reload} /> : !conflicts.data ? <Skeleton lines={2} /> : conflicts.data.length === 0 ? (
            <p className="apoio">Nenhum conflito aberto.</p>
          ) : (
            <ul className="conflitos">
              {conflicts.data.map((c) => (
                <li key={c.id} className="conflito">
                  <p className="conflito__titulo"><StatusBadge tone="atencao">{KIND_LABEL[c.kind]}</StatusBadge> <strong>{c.key}</strong></p>
                  <dl className="dados dados--compacto">
                    <dt>Atual</dt><dd>{show(c.current_value)}</dd>
                    <dt>Do {c.origin_label}</dt><dd>{show(c.incoming_value)}</dd>
                  </dl>
                  <div className="conflito__acoes">
                    <Button size="pequeno" disabled={!canAct} onClick={() => void resolve(c, "keep")}>Manter o atual</Button>
                    <Button size="pequeno" variant="principal" disabled={!canAct} onClick={() => void resolve(c, "incoming")}>Usar o importado</Button>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </Card>
  );
}
