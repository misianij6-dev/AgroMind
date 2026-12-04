import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { AuthProvider } from "../context/AuthContext";
import { RegisterPage } from "../pages/Auth/AuthPages";

describe("Register page", () => {
  it("warns about a weak password before submitting", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch");
    render(<AuthProvider><MemoryRouter><RegisterPage /></MemoryRouter></AuthProvider>);
    await userEvent.type(screen.getByLabelText(/^Password/), "abcdefgh");
    expect(screen.getByText(/Use at least 8 characters with letters and numbers/)).toBeInTheDocument();
    expect(fetchSpy).not.toHaveBeenCalled();
  });
});
