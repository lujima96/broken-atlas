let pyodide
let grade

self.onmessage = async ({ data }) => {
  if (data.type === 'warm') {
    try {
      const indexURL = new URL('./python/', self.location.href).href
      const [graderSource, runtime] = await Promise.all([
        fetch(new URL('./grader.py', self.location.href)).then(response => {
          if (!response.ok) throw new Error('Could not load the Python grader.')
          return response.text()
        }),
        Promise.resolve().then(() => {
          importScripts(`${indexURL}pyodide.js`)
          return self.loadPyodide({ indexURL })
        }),
      ])
      pyodide = runtime
      pyodide.runPython(graderSource)
      grade = pyodide.globals.get('grade')
      self.postMessage({ type: 'ready' })
    } catch (error) {
      self.postMessage({ type: 'fatal', message: String(error) })
    }
    return
  }

  if (data.type === 'execute' && grade) {
    const started = performance.now()
    let stdout = ''
    const output = line => {
      if (stdout.length >= 8000) return
      stdout += line.slice(0, 8000 - stdout.length) + '\n'
    }
    pyodide.setStdout({ batched: output })
    pyodide.setStderr({ batched: output })
    try {
      if (data.payload.packages?.length) {
        await pyodide.loadPackage(data.payload.packages)
        self.postMessage({ type: 'executing' })
      }
      const result = JSON.parse(grade(JSON.stringify(data.payload)))
      self.postMessage({ type: 'result', result: {
        ...result,
        stdout: (stdout + (result.stdout ?? '')).slice(0, 8000),
        stderr: result.stderr?.slice(0, 8000),
        duration: Math.round(performance.now() - started),
      } })
    } catch (error) {
      self.postMessage({ type: 'fatal', message: String(error) })
    }
  }
}
