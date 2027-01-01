// Only the demo loads these libraries, and only when a Markdown file opens.
export function renderMarkdown(text) {
  const article = document.createElement("article");
  article.textContent = "Loading Markdown…";
  Promise.all([
    import("./vendor/markdown-it-14.3.3.min.js"),
    import("./vendor/katex-0.19.1/katex.min.js"),
    import("./vendor/dompurify-3.5.1.min.js")
  ]).then(() => {
    if (!article.isConnected) return;
    const markdown = window.markdownit({ html: false }).disable(["image", "link", "autolink"]);
    markdown.inline.ruler.before("escape", "math", (state, silent) => {
      if (state.src[state.pos] !== "$") return false;
      const source = state.src.slice(state.pos, Math.min(state.posMax, state.pos + 4096));
      const match = /^\$\$([\s\S]+?)\$\$|^\$(?!\s)([^$\n]+?)(?<!\s)\$(?!\w)/.exec(source);
      if (!match) return false;
      if (!silent) state.push("math", "", 0).content = match[0];
      state.pos += match[0].length;
      return true;
    });
    let remaining = 32 * 1024;
    markdown.renderer.rules.math = (tokens, index) => {
      const { content } = tokens[index];
      const width = content.startsWith("$$") ? 2 : 1;
      remaining -= content.length + 32;
      if (remaining < 0) throw new RangeError();
      return window.katex.renderToString(content.slice(width, -width), {
        displayMode: width === 2, output: "mathml", trust: false, maxSize: 20, throwOnError: false
      });
    };
    article.replaceChildren(window.DOMPurify.sanitize(markdown.render(text), {
      USE_PROFILES: { html: true, mathMl: true },
      FORBID_TAGS: ["a", "img", "style"],
      ADD_FORBID_CONTENTS: ["annotation"],
      FORBID_ATTR: ["href", "src", "style"],
      RETURN_DOM_FRAGMENT: true
    }));
  }).catch(() => { article.textContent = "Could not render Markdown. Choose Source to read the file."; });
  return article;
}
