import { useEffect } from 'react';

export function useUnsavedChanges(dirty: boolean) {
  useEffect(() => {
    if (!dirty) return;
    function unload(event: BeforeUnloadEvent) {
      event.preventDefault();
      event.returnValue = '';
    }
    function follow(event: MouseEvent) {
      const anchor =
        event.target instanceof Element
          ? event.target.closest('a[href]')
          : null;
      if (
        anchor instanceof HTMLAnchorElement &&
        !event.ctrlKey &&
        !event.metaKey &&
        anchor.target !== '_blank' &&
        anchor.pathname !== location.pathname &&
        !window.confirm('Discard unsaved changes?')
      ) {
        event.preventDefault();
        event.stopPropagation();
      }
    }
    window.addEventListener('beforeunload', unload);
    document.addEventListener('click', follow, true);
    return () => {
      window.removeEventListener('beforeunload', unload);
      document.removeEventListener('click', follow, true);
    };
  }, [dirty]);
}
