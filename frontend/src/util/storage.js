// Two small values kept in the browser: who is signed in, and the chosen language.

function stored(key) {
  const listeners = new Set();
  return {
    get() {
      try {
        return window.localStorage.getItem(key) || "";
      } catch {
        return "";
      }
    },
    set(value) {
      try {
        if (value) window.localStorage.setItem(key, value);
        else window.localStorage.removeItem(key);
      } catch {
        // Private browsing can refuse storage.
      }
      listeners.forEach((listener) => listener());
    },
    subscribe(listener) {
      listeners.add(listener);
      window.addEventListener("storage", listener); // another tab changed it
      return () => {
        listeners.delete(listener);
        window.removeEventListener("storage", listener);
      };
    },
  };
}

export const accountStore = stored("heritage.account");
export const languageStore = stored("heritage.language");
