window.blogStore = {
  setAuth(data) {
    localStorage.setItem("blog-auth", JSON.stringify(data || {}));
  },
  getAuth() {
    try {
      return JSON.parse(localStorage.getItem("blog-auth") || "{}");
    } catch {
      return {};
    }
  },
  clearAuth() {
    localStorage.removeItem("blog-auth");
  },
};
