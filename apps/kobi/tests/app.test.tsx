import axe from "axe-core";
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { App, NAV } from "../src/App";
import { Composer } from "../src/pages/Conversations";
import { installFakeApi, json } from "./fake-api";

async function violations(node: Element) {
  const result = await axe.run(node, { rules: { "color-contrast": { enabled: false } } });
  return result.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(" ")).join(", ")}`);
}

beforeEach(() => {
  window.location.hash = "";
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

describe("estrutura", () => {
  it("a navegação tem as dez áreas pedidas e o console", () => {
    const ids = NAV.flatMap((g) => g.items.map((i) => i.id));
    expect(ids).toEqual(["inicio", "conversas", "historico", "projetos", "memoria", "ferramentas", "ia", "monitoramento", "console", "configuracoes", "perfil"]);
  });

  it("o início mostra o estado real e avisa que não há respostas de IA", async () => {
    installFakeApi();
    const { container } = render(<App />);
    await screen.findByText("O Kobi ainda não gera respostas");
    await screen.findByText("conectado");
    expect(within(screen.getByRole("region", { name: "Estado do Kobi" })).getByRole("img", { name: "Kobi — em repouso" })).toBeTruthy();
    await waitFor(() => expect(screen.getAllByText("Olá").length).toBeGreaterThan(0));
    expect(await violations(container)).toEqual([]);
  });

  it("cada área abre pelo menu e marca a atual", async () => {
    installFakeApi();
    render(<App />);
    for (const item of NAV.flatMap((g) => g.items)) {
      act(() => {
        window.location.hash = item.href.slice(1);
        window.dispatchEvent(new HashChangeEvent("hashchange"));
      });
      const link = screen.getByRole("link", { name: new RegExp(item.label) });
      expect(link.getAttribute("aria-current")).toBe("page");
      expect(await screen.findByRole("heading", { level: 1 })).toBeTruthy();
    }
  });
});

describe("console", () => {
  it("mostra módulos, saúde e o que não existe como não implementado", async () => {
    installFakeApi();
    window.location.hash = "#/console";
    const { container } = render(<App />);
    const table = await screen.findByRole("table", { name: "Módulos do Assistant" });
    expect(within(table).getByText("Gateway de IA")).toBeTruthy();
    expect(within(table).getByText("planejado")).toBeTruthy();
    expect(within(table).getByText("implementado")).toBeTruthy();
    expect(await screen.findByText("Voz ainda não implementada")).toBeTruthy();
    expect(await screen.findByText("72.4")).toBeTruthy();
    expect(await violations(container)).toEqual([]);
  });
});

describe("conexão", () => {
  it("sem o Assistant, avisa, mostra o símbolo desconectado e desabilita as ações", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => { throw new TypeError("Failed to fetch"); }));
    window.location.hash = "#/conversas";
    render(<App pollMs={20} />);
    expect(await screen.findByText("Conectando ao Assistant…")).toBeTruthy();
    expect(await screen.findByText("Sem conexão com o Assistant", {}, { timeout: 3000 })).toBeTruthy();
    expect(screen.getByLabelText("Mensagem")).toHaveProperty("disabled", true);
  });
});

describe("conversa", () => {
  it("envia, mostra a mensagem e diz que não há resposta (nada inventado)", async () => {
    const { calls } = installFakeApi();
    window.location.hash = "#/conversas/1";
    render(<App />);
    const box = await screen.findByLabelText("Mensagem");
    await waitFor(() => expect(box).toHaveProperty("disabled", false));
    fireEvent.change(box, { target: { value: "Resuma meu dia" } });
    fireEvent.click(screen.getByRole("button", { name: "Enviar" }));
    expect(await screen.findByText("Resuma meu dia")).toBeTruthy();
    expect(calls.some((c) => c.method === "POST" && c.path === "/conversations/1/messages")).toBe(true);
    expect(screen.getAllByText(/Sem resposta: o gateway de IA ainda não foi implementado/).length).toBe(2);
    expect(screen.queryByText(/^Kobi$/, { selector: ".mensagem__autor" })).toBeNull();
  });

  it("o envio em andamento mostra o indicador e pode ser cancelado", async () => {
    let aborted = false;
    const onSend = (_text: string, signal: AbortSignal) => new Promise<void>((_resolve, reject) => {
      signal.addEventListener("abort", () => { aborted = true; reject(Object.assign(new Error("cancelado"), { code: "cancelado" })); });
    });
    render(<Composer disabled={false} archived={false} onSend={onSend} ai={null} />);
    fireEvent.change(screen.getByLabelText("Mensagem"), { target: { value: "texto longo" } });
    fireEvent.click(screen.getByRole("button", { name: "Enviar" }));
    expect(await screen.findByText("Enviando…")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Cancelar" }));
    await waitFor(() => expect(aborted).toBe(true));
    expect((screen.getByLabelText("Mensagem") as HTMLTextAreaElement).value).toBe("texto longo");
  });

  it("a escolha de provedor fica desabilitada enquanto o gateway não existe", () => {
    render(<Composer disabled={false} archived={false} onSend={async () => {}} ai={{ gateway: { situacao: "nao_implementado", fase: 5 }, providers: [], selection_allowed: false }} />);
    expect(screen.getByLabelText("Provedor de IA")).toHaveProperty("disabled", true);
    expect(screen.getByText(/A escolha de provedor chega com o gateway de IA/)).toBeTruthy();
  });

  it("um erro do Assistant aparece junto do campo e o texto é mantido", async () => {
    render(<Composer disabled={false} archived={false} ai={null} onSend={async () => { throw new Error("A conversa está arquivada."); }} />);
    fireEvent.change(screen.getByLabelText("Mensagem"), { target: { value: "oi" } });
    fireEvent.click(screen.getByRole("button", { name: "Enviar" }));
    expect(await screen.findByText(/A conversa está arquivada/)).toBeTruthy();
    expect((screen.getByLabelText("Mensagem") as HTMLTextAreaElement).value).toBe("oi");
  });
});

describe("memória", () => {
  it("lixeira vazia e registro com confirmação passam no axe", async () => {
    installFakeApi((method, path) => (method === "POST" && path === "/memories" ? json(201, { id: 9 }) : undefined));
    window.location.hash = "#/memoria";
    const { container } = render(<App />);
    expect(await screen.findByText("Nada registrado ainda")).toBeTruthy();
    expect(await violations(container)).toEqual([]);
  });
});

describe("conhecimento importado", () => {
  const BATCH = { id: 1, origin: "origem-a", origin_label: "Projeto A", source_path: "C:/dados/a.sqlite3", source_sha256: "x", source_version: "7",
    status: "applied", started_at: "2026-12-03T10:00:00+00:00", finished_at: "2026-12-03T10:00:05+00:00",
    report: { origem: "origem-a", rotulo: "Projeto A", arquivo: "a", versao_do_esquema: "7", ja_importados: 0, unidos_a_existentes: 1,
      recusados_por_parecer_segredo: 1, conflitos: 1, avisos: [],
      criados: { conversas: 2, mensagens: 5, memorias: 9, projetos: 2, preferencias: 2, atividades: 1, registros_arquivados: 3 } } };
  const CONFLICT = { id: 4, kind: "preferencia", key: "nome", current_value: "Ana Clara", incoming_value: "Ana", origin: "origem-b",
    origin_label: "Projeto B", status: "open", resolution: "", created_at: "2026-12-03T10:00:05+00:00" };

  it("o console mostra a importação e resolve um conflito pela escolha do usuário", async () => {
    let resolved = false;
    const { calls } = installFakeApi((method, path, body) => {
      if (path === "/migration/batches") return [BATCH];
      if (path.startsWith("/migration/conflicts") && method === "GET") return resolved ? [] : [CONFLICT];
      if (path === "/migration/archived") return [{ origin: "origem-a", origin_label: "Projeto A", table: "goals", count: 1 }];
      if (path === "/migration/conflicts/4/resolve") { resolved = (body as { choice: string }).choice === "incoming"; return { id: 4, status: "resolved", resolution: "incoming" }; }
      return undefined;
    });
    window.location.hash = "#/console";
    const { container } = render(<App />);
    expect(await screen.findByText(/2 conversas, 5 mensagens, 9 memórias, 2 projetos/)).toBeTruthy();
    expect(screen.getByText(/goals \(1\)/)).toBeTruthy();
    expect(await screen.findByText("Ana Clara")).toBeTruthy();
    expect(screen.getByText("Do Projeto B")).toBeTruthy();
    expect(await violations(container)).toEqual([]);
    fireEvent.click(screen.getByRole("button", { name: "Usar o importado" }));
    await waitFor(() => expect(calls.some((c) => c.method === "POST" && c.path === "/migration/conflicts/4/resolve")).toBe(true));
    expect(calls.find((c) => c.path === "/migration/conflicts/4/resolve")?.body).toEqual({ choice: "incoming" });
    expect(await screen.findByText("Nenhum conflito aberto.")).toBeTruthy();
  });

  it("conversas importadas mostram de onde vieram; as do próprio Kobi, não", async () => {
    installFakeApi((method, path) => (method === "GET" && path.startsWith("/conversations?") || path === "/conversations"
      ? [{ id: 9, title: "Conversas de 12/11/2026", project_id: null, started_at: "2026-11-12T12:00:00+00:00", updated_at: "2026-11-12T12:00:00+00:00",
          archived: true, message_count: 4, preview: "que horas são?", origin: "origem-a", origin_label: "Projeto A" },
         { id: 10, title: "Hoje", project_id: null, started_at: "2026-12-03T12:00:00+00:00", updated_at: "2026-12-03T12:00:00+00:00",
          archived: false, message_count: 1, preview: "oi", origin: "kobi", origin_label: "Kobi" }]
      : undefined));
    window.location.hash = "#/conversas";
    render(<App />);
    expect(await screen.findByText("veio do Projeto A")).toBeTruthy();
    expect(screen.queryByText("veio do Kobi")).toBeNull();
  });
});

