"use client";

import { useState , type ReactNode } from "react";
import { useAction } from "@/util/hooks";
import { useLanguage } from "./providers";
import { ErrorNote } from "./states";
import { Button, Dialog } from "./ui";

/** A button that asks first. `onConfirm` does the work; the window stays open and shows the error if it fails. */
export default function ConfirmButton({ label, title, children, confirmLabel, onConfirm, kind = "danger", ...button }: { label?: any; title?: any; children?: ReactNode; confirmLabel?: any; onConfirm?: (...args: any[]) => any; kind?: any; [key: string]: any }) {
  const { t } = useLanguage();
  const [open, setOpen] = useState(false);
  const action = useAction();
  // Not while it is still working, or nobody would see it fail.
  const close = () => action.busy || setOpen(false);
  const confirm = () =>
    action.run(async () => {
      await onConfirm?.();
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
        <Dialog title={title} onClose={close}>
          <div className="text-soft">{children}</div>
          <ErrorNote error={action.error} className="mt-4" />
          <div className="mt-6 flex flex-wrap gap-3">
            <Button onClick={confirm} busy={action.busy}>
              {confirmLabel}
            </Button>
            <Button kind="outline" disabled={action.busy} onClick={close}>
              {t("Go back", "رجوع")}
            </Button>
          </div>
        </Dialog>
      )}
    </>
  );
}
