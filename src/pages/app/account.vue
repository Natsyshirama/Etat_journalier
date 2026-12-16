<template>
  <main class="account-page">
    <header class="account-heading">
      <p class="account-eyebrow">ESPACE PERSONNEL</p>
      <h1>Mon compte</h1>
    </header>

    <v-alert
      v-if="account?.must_change_password"
      type="warning"
      variant="tonal"
      class="mb-5"
    >
      Un administrateur a réinitialisé votre mot de passe. Modifiez-le pour continuer.
    </v-alert>

    <v-alert v-if="errorMessage" type="error" variant="tonal" class="mb-5">
      {{ errorMessage }}
    </v-alert>
    <v-alert v-if="successMessage" type="success" variant="tonal" class="mb-5">
      {{ successMessage }}
    </v-alert>

    <div class="account-grid">
      <v-card class="account-panel" variant="outlined">
        <v-card-title>Informations personnelles</v-card-title>
        <v-card-text>
          <v-text-field label="Nom d'utilisateur" :model-value="account?.username || ''" readonly />
          <v-text-field label="Adresse e-mail" :model-value="account?.email || ''" readonly />
          <v-text-field label="Matricule" :model-value="account?.immatricule || ''" readonly />
          <v-text-field label="Rôle" :model-value="account?.privillege || 'Utilisateur'" readonly />
          <v-text-field label="Créé le" :model-value="formatDate(account?.created_at)" readonly />
        </v-card-text>
      </v-card>

      <v-card class="account-panel" variant="outlined">
        <v-card-title>Modifier le mot de passe</v-card-title>
        <v-card-text>
          <form @submit.prevent="changePassword">
            <v-text-field
              v-model="currentPassword"
              label="Mot de passe actuel ou temporaire"
              type="password"
              autocomplete="current-password"
              required
            />
            <v-text-field
              v-model="newPassword"
              label="Nouveau mot de passe"
              type="password"
              autocomplete="new-password"
              minlength="12"
              required
            />
            <v-text-field
              v-model="confirmPassword"
              label="Confirmer le nouveau mot de passe"
              type="password"
              autocomplete="new-password"
              minlength="12"
              required
            />
            <v-btn
              color="primary"
              type="submit"
              :loading="saving"
              :disabled="loading || !account"
            >
              Mettre à jour le mot de passe
            </v-btn>
          </form>
        </v-card-text>
      </v-card>
    </div>
  </main>
</template>

<script setup>
import { inject, onMounted, ref } from 'vue'

const api = inject('api')
const account = ref(null)
const currentPassword = ref('')
const newPassword = ref('')
const confirmPassword = ref('')
const loading = ref(true)
const saving = ref(false)
const errorMessage = ref('')
const successMessage = ref('')

const formatDate = (value) => {
  if (!value) return ''
  return new Date(value).toLocaleString('fr-FR')
}

const loadAccount = async () => {
  loading.value = true
  errorMessage.value = ''
  try {
    const response = await fetch(`${api}/api/account/me`, {
      headers: { Authorization: `Bearer ${localStorage.getItem('access_token')}` }
    })
    const data = await response.json()
    if (!response.ok) {
      throw new Error(data.detail || 'Impossible de charger le compte')
    }
    account.value = data
  } catch (error) {
    errorMessage.value = error.message
    if (error.message.includes('Non authentifié') || error.message.includes('Token')) {
      localStorage.removeItem('access_token')
      window.location.replace('/login')
    }
  } finally {
    loading.value = false
  }
}

const changePassword = async () => {
  errorMessage.value = ''
  successMessage.value = ''
  if (newPassword.value.length < 12) {
    errorMessage.value = 'Le nouveau mot de passe doit contenir au moins 12 caractères.'
    return
  }
  if (newPassword.value !== confirmPassword.value) {
    errorMessage.value = 'Les nouveaux mots de passe ne correspondent pas.'
    return
  }

  saving.value = true
  try {
    const formData = new FormData()
    formData.append('current_password', currentPassword.value)
    formData.append('new_password', newPassword.value)
    const response = await fetch(`${api}/api/account/password`, {
      method: 'PUT',
      headers: { Authorization: `Bearer ${localStorage.getItem('access_token')}` },
      body: formData
    })
    const data = await response.json()
    if (!response.ok) {
      throw new Error(data.detail || 'Impossible de modifier le mot de passe')
    }

    localStorage.setItem('access_token', data.access_token)
    account.value.must_change_password = false
    currentPassword.value = ''
    newPassword.value = ''
    confirmPassword.value = ''
    successMessage.value = data.message
    window.dispatchEvent(new CustomEvent('auth-state-changed', {
      detail: { mustChangePassword: false }
    }))
  } catch (error) {
    errorMessage.value = error.message
  } finally {
    saving.value = false
  }
}

onMounted(loadAccount)
</script>

<style scoped>
.account-page {
  height: calc(100vh - 72px);
  overflow: auto;
  padding: 28px clamp(16px, 3vw, 40px);
  background: #f3f6f2;
}

.account-heading {
  margin-bottom: 22px;
}

.account-eyebrow {
  margin: 0 0 4px;
  color: #39704b;
  font-size: 0.75rem;
  font-weight: 700;
}

.account-heading h1 {
  margin: 0;
  color: #1d2b22;
  font-size: 1.8rem;
  font-weight: 700;
}

.account-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 20px;
  max-width: 1120px;
}

.account-panel {
  border-radius: 6px;
  background: #fff;
}

@media (max-width: 760px) {
  .account-page {
    height: calc(100vh - 56px);
  }

  .account-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>