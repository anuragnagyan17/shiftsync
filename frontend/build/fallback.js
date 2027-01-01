import { compile } from "@tailwindcss/node";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import postcss from "postcss";

// The server-rendered pages load their own stylesheet before React starts.
// Keep its public URL and avoid global utility or reset rules in that file.
export function djangoFallback() {
  const source = resolve("build/django-fallback.css");
  return {
    name: "shiftsync-django-fallback",
    async buildStart() {
      this.addWatchFile(source);
      const compiler = await compile(await readFile(source, "utf8"), {
        base: dirname(source),
        onDependency: (file) => this.addWatchFile(file),
      });
      const css = postcss.parse(compiler.build([]));
      css.walk((node) => {
        node.raws.before = "";
        node.raws.after = "";
        if (node.type === "rule" || node.type === "atrule")
          node.raws.between = "";
        if (node.type === "decl") node.raws.between = ":";
      });
      await mkdir(resolve("../backend/apps/static/roster"), {
        recursive: true,
      });
      await writeFile(
        resolve("../backend/apps/static/roster/site.css"),
        css.toString() + "\n",
      );
    },
  };
}
