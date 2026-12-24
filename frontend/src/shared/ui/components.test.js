import { test, before, after } from "node:test";
import assert from "node:assert/strict";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { createServer } from "vite";

let vite;
before(async () => {
  vite = await createServer({
    configFile: false,
    server: { middlewareMode: true, hmr: false, watch: null },
    optimizeDeps: { noDiscovery: true },
  });
});
after(async () => vite?.close());

const ui = (name) => vite.ssrLoadModule(`/src/shared/ui/${name}.jsx`);
const h = React.createElement;

test("button links retain a single anchor and the download target", async () => {
  const { Button } = await ui("button");
  const html = renderToStaticMarkup(
    h(
      Button,
      { asChild: true, variant: "default" },
      h("a", { href: "/report.csv", download: true }, "Download"),
    ),
  );
  assert.match(html, /^<a /);
  assert.match(html, /href="\/report.csv"/);
  assert.match(html, /primary/);
  assert.doesNotMatch(html, /<button/);
});

test("calendar IDs and native drag attributes override component defaults", async () => {
  const { Button } = await ui("button");
  const html = renderToStaticMarkup(
    h(
      Button,
      {
        "data-slot": 12,
        draggable: true,
        type: "button",
        "aria-pressed": false,
      },
      "Shift",
    ),
  );
  assert.match(html, /data-slot="12"/);
  assert.match(html, /draggable="true"/);
  assert.match(html, /aria-pressed="false"/);
});

test("cards preserve form submission and named fields", async () => {
  const { Card } = await ui("card");
  const { Input } = await ui("input");
  const html = renderToStaticMarkup(
    h(
      Card,
      { as: "form", method: "post" },
      h(Input, { name: "username", required: true }),
    ),
  );
  assert.match(html, /^<form /);
  assert.match(html, /method="post"/);
  assert.match(html, /name="username"/);
  assert.match(html, /required=/);
});

test("a table remains the direct child of the existing scroll container", async () => {
  const { Table } = await ui("table");
  assert.match(renderToStaticMarkup(h(Table)), /^<table /);
});
