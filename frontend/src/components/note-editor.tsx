"use client";

// De enige plek met Tiptap. De editor levert precies wat de backend toestaat
// (`backend/src/aimm/equity_intelligence/content.py`): alinea, kop 2 en 3, vet, cursief,
// opsomming, genummerde lijst, citaat, harde regelovergang en bronverwijzing. Plakken houdt
// via het schema alleen die opmaak over. Ongedaan maken en opnieuw: Ctrl+Z en Ctrl+Y.

import { EditorContent, Node, useEditor, useEditorState, type Editor, type JSONContent } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import { useEffect, useRef, useState } from "react";

// Wat de dossierpagina over een bron weet: label, of hij nog bestaat en waar zijn bewaarde tekst
// nu staat (`found`, documentketen 2b): null is "citaat ontbreekt", zonder waarde (een net
// ingevoegde bron) de eigen positie.
export type SourceLabel = { filename: string | null; pdf: boolean; available: boolean; found?: number | null };
export type SourceLabels = Map<string, SourceLabel>;
// Een document waaruit een bron kan worden ingevoegd: extractie gereed, `count` pagina's of passages.
export type SourceDocument = { id: string; filename: string; pdf: boolean; count: number };

export function sourceKey(documentId: string, position: number): string {
  return `${documentId}#${position}`;
}

export const UNAVAILABLE = "bron niet meer beschikbaar";
export const NO_QUOTE = "citaat ontbreekt";

function labelText(label: SourceLabel | undefined, position: number): string {
  if (label && !label.available) return UNAVAILABLE;
  if (label?.found === null) return NO_QUOTE;
  const name = label?.filename ?? "bron";
  return label?.pdf ? `${name} p. ${position}` : `${name} passage ${position}`;
}

// Een nieuwe notitie begint leeg: één lege alinea, zonder voorgevulde koppen.
export const NEW_NOTE: JSONContent = { type: "doc", content: [{ type: "paragraph" }] };

// Een bronverwijzing: alleen document-ID en positie; het label komt bij het lezen van Evidence.
// De link opent de lezer van het dossier in een nieuw tabblad; deze editor blijft staan.
// Het label van een bron: wat de API bij het openen of na het opslaan gaf, anders het document
// uit Bron invoegen. Nieuwe labels tekenen elke getoonde bron opnieuw. Zonder labels (null) heeft
// de server de vindplaatsen na het opslaan nog niet bevestigd: dan de laatste labels als tekst,
// zonder link (documentketen 2b).
class SourceRegistry {
  private documents: SourceDocument[] = [];
  private readonly views = new Set<() => void>();
  private labels: SourceLabels;
  confirmed: boolean;

  constructor(labels: SourceLabels | null) {
    this.labels = labels ?? new Map();
    this.confirmed = labels !== null;
  }

  update(documents: SourceDocument[]) {
    this.documents = documents;
  }

  setLabels(labels: SourceLabels | null) {
    if (labels === this.labels || (labels === null && !this.confirmed)) return;
    this.confirmed = labels !== null;
    this.labels = labels ?? this.labels;
    for (const render of this.views) render();
  }

  watch(render: () => void): () => void {
    this.views.add(render);
    return () => this.views.delete(render);
  }

  resolve(documentId: string, position: number): SourceLabel | undefined {
    const known = this.labels.get(sourceKey(documentId, position));
    if (known) return known;
    const document = this.documents.find((item) => item.id === documentId);
    return document && { filename: document.filename, pdf: document.pdf, available: true };
  }
}

function sourceReference(securityId: string, registry: SourceRegistry) {
  return Node.create({
    name: "sourceReference",
    group: "inline",
    inline: true,
    atom: true,
    selectable: true,
    addAttributes() {
      return {
        documentId: {
          default: null,
          parseHTML: (element) => element.getAttribute("data-document-id"),
          renderHTML: (attributes) => ({ "data-document-id": String(attributes.documentId) }),
        },
        position: {
          default: null,
          parseHTML: (element) => Number(element.getAttribute("data-position")),
          renderHTML: (attributes) => ({ "data-position": String(attributes.position) }),
        },
      };
    },
    parseHTML() {
      return [{ tag: "span[data-source-reference]" }];
    },
    renderHTML({ HTMLAttributes }) {
      return ["span", { ...HTMLAttributes, "data-source-reference": "" }];
    },
    addNodeView() {
      return ({ node }) => {
        const documentId = String(node.attrs.documentId);
        const dom = document.createElement("span");
        const render = () => {
          const label = registry.resolve(documentId, Number(node.attrs.position));
          const position = label?.found ?? Number(node.attrs.position);
          dom.className = "source-reference";
          dom.replaceChildren();
          if (!registry.confirmed || (label && (!label.available || label.found === null))) {
            dom.textContent = labelText(label, position);
            dom.classList.add("unavailable");
            return;
          }
          const link = document.createElement("a");
          const query = new URLSearchParams({ document: documentId, positie: String(position) });
          link.href = `/aandelen/${encodeURIComponent(securityId)}?${query.toString()}`;
          link.target = "_blank";
          link.rel = "noopener";
          link.textContent = labelText(label, position);
          // In een bewerkbaar veld volgt een browser een link niet vanzelf.
          link.addEventListener("click", (event) => {
            event.preventDefault();
            window.open(link.href, "_blank", "noopener");
          });
          dom.append(link);
        };
        render();
        return { dom, destroy: registry.watch(render) };
      };
    },
  });
}

function Toolbar({ editor, documents }: { editor: Editor; documents: SourceDocument[] }) {
  const active = useEditorState({
    editor,
    selector: ({ editor: current }) => ({
      h2: current.isActive("heading", { level: 2 }),
      h3: current.isActive("heading", { level: 3 }),
      bold: current.isActive("bold"),
      italic: current.isActive("italic"),
      bullet: current.isActive("bulletList"),
      ordered: current.isActive("orderedList"),
      quote: current.isActive("blockquote"),
    }),
  });
  const [picking, setPicking] = useState(false);
  const [documentId, setDocumentId] = useState("");
  const [position, setPosition] = useState("1");
  const chosen = documents.find((item) => item.id === documentId);
  const number = Number(position);
  const valid = chosen !== undefined && Number.isInteger(number) && number >= 1 && number <= chosen.count;

  function insert() {
    if (!chosen || !valid) return;
    editor.chain().focus().insertContent({ type: "sourceReference", attrs: { documentId: chosen.id, position: number } }).run();
    setPicking(false);
  }

  const button = (label: string, pressed: boolean, run: () => void) => (
    <button type="button" className="btn-sm" aria-pressed={pressed} onMouseDown={(event) => event.preventDefault()}
      onClick={run}>{label}</button>
  );
  // Vier groepen: koppen, nadruk, blokken en bronnen.
  return (
    <div className="toolbar note-toolbar" role="toolbar" aria-label="Opmaak">
      <span className="note-toolbar-group">
        {button("Kop", active.h2, () => editor.chain().focus().toggleHeading({ level: 2 }).run())}
        {button("Subkop", active.h3, () => editor.chain().focus().toggleHeading({ level: 3 }).run())}
      </span>
      <span className="note-toolbar-group">
        {button("Vet", active.bold, () => editor.chain().focus().toggleBold().run())}
        {button("Cursief", active.italic, () => editor.chain().focus().toggleItalic().run())}
      </span>
      <span className="note-toolbar-group">
        {button("Opsomming", active.bullet, () => editor.chain().focus().toggleBulletList().run())}
        {button("Genummerde lijst", active.ordered, () => editor.chain().focus().toggleOrderedList().run())}
        {button("Citaat", active.quote, () => editor.chain().focus().toggleBlockquote().run())}
      </span>
      <span className="note-toolbar-group note-toolbar-source">
        <button type="button" className="btn-sm" aria-expanded={picking} onClick={() => setPicking(!picking)}>
          Bron invoegen</button>
      </span>
      {picking && (
        <div className="form-row box" role="group" aria-label="Bron invoegen">
          {documents.length === 0 ? <p>Geen document met uitgelezen tekst.</p> : <>
            <label htmlFor="source-document">Document</label>
            <select id="source-document" value={documentId} onChange={(event) => setDocumentId(event.target.value)}>
              <option value="" disabled>Kies een document…</option>
              {documents.map((item) => <option key={item.id} value={item.id}>{item.filename}</option>)}
            </select>
            <label htmlFor="source-position">{chosen?.pdf === false ? "Passagenummer" : "Paginanummer"}</label>
            <input id="source-position" type="number" min={1} max={chosen?.count} value={position}
              onChange={(event) => setPosition(event.target.value)} />
            <button type="button" disabled={!valid} onClick={insert}>Invoegen</button>
          </>}
          <button type="button" onClick={() => setPicking(false)}>Annuleren</button>
        </div>
      )}
    </div>
  );
}

const EDITOR_PROPS = { attributes: { "aria-label": "Notitie", class: "note-content" } };

// Eén editor per geopende notitie: de ouder geeft een nieuwe `key` bij een andere notitie of
// een geladen nieuwe versie. `onChange` krijgt bij elke wijziging de actuele inhoud.
export function NoteEditor({ securityId, content, labels, documents, onChange }: {
  securityId: string; content: JSONContent; labels: SourceLabels | null; documents: SourceDocument[];
  onChange: (content: JSONContent) => void;
}) {
  const [registry] = useState(() => new SourceRegistry(labels));
  const changed = useRef(onChange);
  useEffect(() => { changed.current = onChange; }, [onChange]);
  useEffect(() => { registry.update(documents); }, [registry, documents]);
  useEffect(() => { registry.setLabels(labels); }, [registry, labels]);
  // Stabiele opties: een nieuwe extensielijst bij een rerender laat Tiptap de editor
  // opnieuw instellen, en dan gaan tijdens snel typen toetsaanslagen verloren.
  const [extensions] = useState(() => [
    StarterKit.configure({
      heading: { levels: [2, 3] },
      code: false,
      codeBlock: false,
      horizontalRule: false,
      strike: false,
      underline: false,
      link: false,
    }),
    sourceReference(securityId, registry),
  ]);
  const editor = useEditor({
    // Niet renderen op de server: voorkomt hydratatiefouten in Next.js.
    immediatelyRender: false,
    extensions,
    content,
    editorProps: EDITOR_PROPS,
    onUpdate: ({ editor: current }) => changed.current(current.getJSON()),
  });
  if (!editor) return null;
  return <div className="note-editor">
    <Toolbar editor={editor} documents={documents} />
    <EditorContent editor={editor} />
  </div>;
}
