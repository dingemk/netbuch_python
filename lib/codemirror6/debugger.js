import {
  Compartment, Decoration, EditorState, EditorView, GutterMarker,
  StateEffect, StateField, gutter,
} from "./codemirror.js?v=syntax-2";

export function createDebuggerExtension(onBreakpoint) {
  const update = StateEffect.define();
  const readOnly = new Compartment();
  const state = StateField.define({
    create: () => ({ line: null, breakpoints: [] }),
    update(value, transaction) {
      if (transaction.docChanged) value = { line: null, breakpoints: [] };
      for (const effect of transaction.effects) {
        if (effect.is(update)) value = effect.value;
      }
      return value;
    },
    provide: field => EditorView.decorations.from(field, value => {
      if (value.line == null) return Decoration.none;
      return Decoration.set([
        Decoration.line({ class: "debug-current-line" }).range(value.line),
      ]);
    }),
  });
  // Store a document position rather than a line number for decorations.
  const breakpointMarker = new class extends GutterMarker {
    toDOM() {
      const dot = document.createElement("span");
      dot.className = "debug-breakpoint-dot";
      dot.title = "Haltepunkt entfernen";
      return dot;
    }
  }();
  const spacer = new class extends GutterMarker {
    toDOM() {
      const space = document.createElement("span");
      space.className = "debug-gutter-space";
      return space;
    }
  }();
  return {
    extensions: [
      readOnly.of([]), state,
      gutter({
        class: "debug-gutter",
        initialSpacer: () => spacer,
        lineMarker: (view, line) => view.state.field(state).breakpoints.includes(line.from) ? breakpointMarker : null,
        lineMarkerChange: transaction => transaction.startState.field(state) !== transaction.state.field(state),
        domEventHandlers: {
          pointerdown(view, line, event) {
            event.preventDefault();
            onBreakpoint(view.state.doc.lineAt(line.from).number);
            return true;
          },
        },
      }),
    ],
    setState(view, line, breakpoints) {
      const position = number => view.state.doc.line(Math.min(Math.max(1, number), view.state.doc.lines)).from;
      view.dispatch({ effects: update.of({ line: line ? position(line) : null, breakpoints: breakpoints.map(position) }) });
      if (line) view.dispatch({ effects: EditorView.scrollIntoView(position(line), { y: "nearest" }) });
    },
    setReadOnly(view, value) {
      view.dispatch({ effects: readOnly.reconfigure([
        EditorState.readOnly.of(value), EditorView.editable.of(!value),
      ]) });
    },
  };
}
