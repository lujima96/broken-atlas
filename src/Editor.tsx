import { forwardRef, useEffect, useImperativeHandle, useRef } from 'react'
import { closeBrackets, closeBracketsKeymap } from '@codemirror/autocomplete'
import { python } from '@codemirror/lang-python'
import { defaultKeymap, history, historyKeymap, indentWithTab } from '@codemirror/commands'
import { bracketMatching, HighlightStyle, indentOnInput, indentUnit, syntaxHighlighting } from '@codemirror/language'
import { EditorState, StateEffect, StateField } from '@codemirror/state'
import { Decoration, EditorView, drawSelection, highlightActiveLine, highlightActiveLineGutter, keymap, lineNumbers } from '@codemirror/view'
import { tags } from '@lezer/highlight'

const markLine = StateEffect.define<number | null>()
const errorLines = StateField.define({
  create: () => Decoration.none,
  update(value, transaction) {
    if (transaction.docChanged) value = Decoration.none
    for (const effect of transaction.effects) {
      if (!effect.is(markLine)) continue
      const line = effect.value
      value = line && line <= transaction.state.doc.lines
        ? Decoration.set([Decoration.line({ class: 'cm-atlas-error' }).range(transaction.state.doc.line(line).from)])
        : Decoration.none
    }
    return value
  },
  provide: field => EditorView.decorations.from(field),
})

const colors = HighlightStyle.define([
  { tag: [tags.keyword, tags.operatorKeyword], color: '#d5a7eb' },
  { tag: [tags.function(tags.definition(tags.variableName)), tags.function(tags.variableName)], color: '#a0c7ef' },
  { tag: [tags.string, tags.special(tags.string)], color: '#a3cb9c' },
  { tag: [tags.number, tags.bool, tags.null], color: '#e7b783' },
  { tag: [tags.comment], color: '#87959c', fontStyle: 'italic' },
  { tag: [tags.operator, tags.punctuation], color: '#b3bfcf' },
])

export interface EditorHandle {
  jump: (line: number) => void
  mark: (line: number | null) => void
  focus: () => void
}

interface Props {
  initialCode: string
  plainText?: boolean
  label?: string
  onChange: (code: string) => void
}

export const Editor = forwardRef<EditorHandle, Props>(function Editor({ initialCode, plainText, label = 'Python code editor', onChange }, ref) {
  const container = useRef<HTMLDivElement>(null)
  const view = useRef<EditorView | null>(null)
  const handler = useRef(onChange)
  handler.current = onChange
  const starter = useRef(initialCode)

  useEffect(() => {
    if (!container.current) return
    const editor = new EditorView({
      parent: container.current,
      state: EditorState.create({
        doc: starter.current,
        extensions: [
          lineNumbers(),
          history(),
          indentOnInput(),
          indentUnit.of('    '),
          EditorState.tabSize.of(4),
          ...(plainText ? [] : [python()]),
          bracketMatching(),
          closeBrackets(),
          drawSelection(),
          EditorView.lineWrapping,
          highlightActiveLine(),
          highlightActiveLineGutter(),
          errorLines,
          keymap.of([...closeBracketsKeymap, ...defaultKeymap, ...historyKeymap, indentWithTab]),
          syntaxHighlighting(colors),
          EditorView.darkTheme.of(true),
          EditorView.contentAttributes.of({
            'aria-label': label,
            'aria-describedby': 'editor-help',
            'spellcheck': 'false',
          }),
          EditorView.updateListener.of(update => {
            if (update.docChanged) handler.current(update.state.doc.toString())
          }),
        ],
      }),
    })
    view.current = editor
    return () => { editor.destroy(); view.current = null }
  }, [])

  useImperativeHandle(ref, () => ({
    jump(line) {
      const editor = view.current
      if (!editor || line < 1 || line > editor.state.doc.lines) return
      editor.dispatch({ selection: { anchor: editor.state.doc.line(line).from }, scrollIntoView: true })
      editor.focus()
    },
    mark(line) { view.current?.dispatch({ effects: markLine.of(line) }) },
    focus() { view.current?.focus() },
  }), [])

  return <div className="editor-surface" ref={container} />
})
