import React from "react";
import { Header } from "../../shared/ui/Overview.jsx";
import { Requests } from "./Requests.jsx";

export function Leave() {
  return (
    <>
      <Header
        title="Leave requests"
        subtitle="Review pending requests and the 10 latest submissions with decisions."
      />
      <Requests manager />
    </>
  );
}
