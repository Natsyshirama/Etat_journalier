export default {
  install(app) {
    const apiBase = import.meta.env.VITE_API_BASE_URL ||
      `${window.location.protocol}//${window.location.hostname}:8000`
    app.config.globalProperties.$api = apiBase
    app.provide('api', apiBase)
  }
}
