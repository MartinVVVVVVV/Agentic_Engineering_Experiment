import { renderToStaticMarkup } from "react-dom/server";
import { expect, test } from "vitest";
import RootLayout from "../../src/app/layout";
import Home from "../../src/app/page";

test("the foundation home page has a main landmark and an AdvisorOne heading", () => {
  const html = renderToStaticMarkup(<Home />);

  expect(html).toContain("<main>");
  expect(html).toContain("<h1>AdvisorOne</h1>");
});

test("the foundation document declares its language and renders page content", () => {
  const html = renderToStaticMarkup(
    <RootLayout>
      <Home />
    </RootLayout>,
  );

  expect(html).toContain('<html lang="en">');
  expect(html).toContain("<h1>AdvisorOne</h1>");
});
