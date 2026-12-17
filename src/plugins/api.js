export default {
  install(app) {
<<<<<<< HEAD
    // ✅ Définit une propriété globale accessible dans tous les composants
    app.config.globalProperties.$api = 'http://10.192.251.170:8000'

    // ✅ (optionnel) Tu peux aussi l’ajouter à app.provide pour l’injecter avec `inject()`
    app.provide('api', app.config.globalProperties.$api)
=======
    const apiBase = import.meta.env.VITE_API_BASE_URL ||
      `${window.location.protocol}//${window.location.hostname}:8000`
    app.config.globalProperties.$api = apiBase
    app.provide('api', apiBase)
>>>>>>> modif
  }
}
