import { useEffect, useRef, type ReactNode } from 'react';

interface ModalProps {
  label: string;
  onClose: () => void;
  children: ReactNode;
  drawer?: boolean;
}

export function Modal({ label, onClose, children, drawer }: ModalProps) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dialog = ref.current;
    dialog?.showModal();
    return () => dialog?.close();
  }, []);
  return (
    <dialog
      ref={ref}
      aria-label={label}
      onCancel={(event) => {
        event.preventDefault();
        onClose();
      }}
      onClick={(event) => {
        if (event.target === ref.current) onClose();
      }}
      className={
        drawer
          ? 'm-0 h-dvh max-h-none w-72 max-w-[90vw] overflow-y-auto bg-surface p-0 backdrop:bg-slate-900/40'
          : 'w-[min(32rem,92vw)] rounded-xl border border-surface-border bg-surface p-0 shadow-xl backdrop:bg-slate-900/40'
      }
    >
      <div>{children}</div>
    </dialog>
  );
}
