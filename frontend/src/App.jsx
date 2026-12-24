import { Button } from "./shared/ui/button.jsx";
import { pages } from "./routes/pages.js";
import React from "react";
import { useLayoutEffect } from "react";
import { d } from "./shared/workspace.jsx";
import { Brand } from "./shared/ui/Identity.jsx";
import { Frame } from "./layouts/Frame.jsx";
import { Join } from "./components/organizations/Join.jsx";
import { Public } from "./components/authentication/Public.jsx";

export function App() {
  useLayoutEffect(() => {
    const fallback = document.getElementById("legacy");
    const css = document.querySelector('link[href*="roster/site.css"]');
    fallback.hidden = true;
    if (css) css.disabled = true;
    return () => {
      fallback.hidden = false;
      if (css) css.disabled = false;
    };
  }, []);
  const Page = pages[d.page];
  if (!Page)
    return (
      <div className="public max-w-[1240px] m-auto [padding:27px_5%_65px] max-[780.01px]:[&_header_.quiet_span]:hidden max-[520.01px]:[&_.logo]:text-[18px] max-[520.01px]:[&_.logo_svg]:w-[28px] [&>h1]:[margin:60px_0_24px] [&>.button]:w-fit">
        <Brand />
        <h1 className="text-[31px] font-[710] leading-[1.23] tracking-[-0.045em] max-[520.01px]:text-[27px]">
          {d.page === "403"
            ? "You don’t have access to this page"
            : "Page not found"}
        </h1>
        <Button asChild>
          <a className="button" href="/">
            Return home
          </a>
        </Button>
      </div>
    );
  return Page === Public || Page === Join ? (
    <Page />
  ) : (
    <Frame>
      <Page />
    </Frame>
  );
}
