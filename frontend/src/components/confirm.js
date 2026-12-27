"use client";

import { useState } from "react";
import { useAction } from "@/util/hooks";
import { useLanguage } from "./providers";
import { ErrorNote } from "./states";
import { Button, Dialog } from "./ui";

/** A button that asks first. `onConfirm` does the work; the window stays open and shows the error if it fails. */
export default function ConfirmButton({ label, title, children, confirmLabel, onConfirm, kind = "danger", ...button }) {
  const { t } = useLanguage();
  const [open, setOpen] = useState(false);
  const action = useAction();
  const confirm = () =>
    action.run(async () => {
      await onConfirm();
      setOpen(false);
    });
  return (
    <>
      <Button
        kind={kind}
        onClick={() => {
          action.clear();
          setOpen(true);
        }}
        {...button}
      >
        {label}
      </Button>
      {open && (
        <Dialog title={title} onClose={() => setOpen(false)}>
          <div className="text-soft">{children}</div>
          <ErrorNote error={action.error} className="mt-4" />
          <div className="mt-6 flex flex-wrap gap-3">
            <Button onClick={confirm} busy={action.busy}>
              {confirmLabel}
            </Button>
            <Button kind="outline" onClick={() => setOpen(false)}>
              {t("Go back", "رجوع")}
            </Button>
          </div>
        </Dialog>
      )}
    </>
  );
}
