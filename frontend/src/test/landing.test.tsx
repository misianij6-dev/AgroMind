import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";
import { AuthProvider } from "../context/AuthContext";
import Landing from "../pages/Landing/Landing";

describe("Landing page", () => {
  it("names the product, offers sign-up and describes every photograph", () => {
    render(<AuthProvider><MemoryRouter><Landing /></MemoryRouter></AuthProvider>);
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(/Kenyan farms/);
    expect(screen.getAllByRole("link", { name: "Create a free account" })[0]).toHaveAttribute("href", "/register");
    for (const im of screen.getAllByRole("img").filter((el) => el.tagName === "IMG")) {
      expect(im.getAttribute("alt")?.length).toBeGreaterThan(10);
    }
    // the example score is the weighted IASDS sum of its parts
    expect(screen.getByRole("group", { name: /Example Intelligence Centre/ })).toHaveTextContent("79.6");
  });
});
