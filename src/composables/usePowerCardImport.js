import { ref } from 'vue'

export function usePowerCardImport() {
  const api = ref('')
  const loading = ref(false)
  const file = ref(null)
  const importDate = ref('')
  const uploadProgress = ref(0)
  const message = ref('')
  const messageType = ref('') // 'success', 'error', 'info'
  const importStats = ref(null)
  const lastLocalTime = ref(null)

  const setApiUrl = (apiUrl) => {
    api.value = apiUrl
  }

  
// nouvelle fonction à ajouter dans le composable
const fetchLastLocalTime = async () => {
  try {
    const response = await fetch(`${api.value}/api/powercard/last_local_time`, {
      headers: {
        'Authorization': `Bearer ${localStorage.getItem('access_token')}`
      }
    })
    const data = await response.json()
    if (response.ok && data.status === 'success') {
      lastLocalTime.value = data.last_local_time
    } else {
      lastLocalTime.value = null
    }
  } catch (err) {
    console.error('fetchLastLocalTime error', err)
    lastLocalTime.value = null
  }
}
  const selectFile = (selectedFile) => {
    if (selectedFile) {
      // Vérifier que c'est un CSV
      if (!selectedFile.name.toLowerCase().endsWith('.csv')) {
        messageType.value = 'error'
        message.value = 'Veuillez sélectionner un fichier CSV'
        return false
      }

      // Vérifier le format du nom: powercard_YYYYMMDD.csv
      const pattern = /^powercard_\d{8}\.csv$/i
      if (!pattern.test(selectedFile.name)) {
        messageType.value = 'error'
        message.value = 'Format de nom invalide. Utilisez: powercard_YYYYMMDD.csv'
        return false
      }

      file.value = selectedFile
      messageType.value = ''
      message.value = ''
      return true
    }
    return false
  }

  const setImportDate = (date) => {
    importDate.value = date
  }

  const uploadFile = async () => {
    if (!file.value || !importDate.value) {
      messageType.value = 'error'
      message.value = 'Veuillez sélectionner un fichier et une date'
      return false
    }

    loading.value = true
    uploadProgress.value = 0
    message.value = ''
    messageType.value = ''

    try {
      const formData = new FormData()
      formData.append('file', file.value)

      const response = await fetch(
        `${api.value}/api/powercard/import?import_date=${importDate.value}`,
        {
          method: 'POST',
          body: formData,
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('access_token')}`
          }
        }
        )

      uploadProgress.value = 100

      const data = await response.json()

      if (response.ok && data.status === 'success') {
        messageType.value = 'success'
        message.value = `✅ ${data.data.messages[0]}`
        importStats.value = data.data
        
        // Réinitialiser le formulaire après succès
        file.value = null
        importDate.value = ''
        
        return true
      } else {
        messageType.value = 'error'
        message.value = `❌ ${data.data?.messages?.[0] || 'Erreur lors de l\'import'}`
        return false
      }
    } catch (error) {
      console.error('Erreur upload:', error)
      messageType.value = 'error'
      message.value = `❌ Erreur: ${error.message}`
      return false
    } finally {
      loading.value = false
    }
  }

const fetchStats = async (date = null, month = null) => {
  try {
    if (date && month) {
      throw new Error('Choisissez une date ou un mois, pas les deux')
    }

    // Vérifier si la date saisie est dans le futur
    if (date) {
      const normalizedDate = normalizeDate(date)

      const today = new Date()
      today.setHours(0, 0, 0, 0)

      const selectedDate = new Date(normalizedDate)

      if (selectedDate > today) {
        messageType.value = 'error'
        message.value = 'La date ne peut pas être dans le futur'
        return null
      }

      date = normalizedDate
    }

    if (month) {
      const [year, monthNumber] = month.split('-').map(Number)
      const today = new Date()
      if (year > today.getFullYear() || (year === today.getFullYear() && monthNumber > today.getMonth() + 1)) {
        messageType.value = 'error'
        message.value = 'Le mois ne peut pas être dans le futur'
        return null
      }
    }

    const params = new URLSearchParams()
    if (date) params.set('import_date', date)
    if (month) params.set('month', month)
    const query = params.toString()
    const url = `${api.value}/api/powercard/stats${query ? `?${query}` : ''}`

    const response = await fetch(url, {
      headers: {
        'Authorization': `Bearer ${localStorage.getItem('access_token')}`
      }
    })

    const data = await response.json()

    if (response.ok) {
      messageType.value = ''
      message.value = ''
      return data.data?.data ?? data.data
    } else {
      throw new Error(data.detail || 'Erreur lors de la récupération des stats')
    }
  } catch (error) {
    console.error('Erreur fetchStats:', error)
    messageType.value = 'error'
    message.value = error.message
    return null
  }
}

  const normalizeDate = (date) => {
  if (!date) return date
  const parts = date.split('/')
  if (parts.length === 3) {
    return `${parts[2]}-${parts[1].padStart(2, '0')}-${parts[0].padStart(2, '0')}`
  }
  return date
}

  const fetchTransactions = async (startDate, endDate = null, limit = 100, offset = 0) => {
    try {
      if (!startDate) {
        throw new Error('Date de début requise')
      }

      const normalizedStart = normalizeDate(startDate)
      
      // Validation: vérifier que les dates ne sont pas dans le futur
      const today = new Date()
      today.setHours(0, 0, 0, 0) // Mettre à minuit pour comparaison correcte

      const startDateObj = new Date(normalizedStart)
      if (startDateObj > today) {
        messageType.value = 'error'
        message.value = 'La date de début ne peut pas être dans le futur'
        return []
      }

      if (endDate) {
        const normalizedEnd = normalizeDate(endDate)
        const endDateObj = new Date(normalizedEnd)
        
        if (endDateObj > today) {
          messageType.value = 'error'
          message.value = 'La date de fin ne peut pas être dans le futur'
          return []
        }
      }

      let url = `${api.value}/api/powercard/transactions?start_date=${normalizedStart}`

      if (endDate) {
        const normalizedEnd = normalizeDate(endDate)
        url += `&end_date=${normalizedEnd}`
      }

      url += `&limit=${limit}&offset=${offset}`

      const response = await fetch(url, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`
        }
      })

      const data = await response.json()

      if (response.ok && data.status === 'success') {
        return data.data?.data ?? data.data
      }

      throw new Error(data.detail || data.data?.error || 'Erreur lors de la récupération des transactions')
    } catch (error) {
      console.error('Erreur fetchTransactions:', error)
      return []
    }
  }

  const clearMessage = () => {
    message.value = ''
    messageType.value = ''
  }

  const fetchTerminalStats = async (date = null, month = null) => {
    try {
      const params = new URLSearchParams()
      if (month) params.set('month', month)
      const query = params.toString()
      const url = date
        ? `${api.value}/api/powercard/stats/by-terminal/${date}`
        : `${api.value}/api/powercard/stats/by-terminal${query ? `?${query}` : ''}`

      const response = await fetch(url, {
        headers: {
          Authorization: `Bearer ${localStorage.getItem('access_token')}`
        }
      })

      const data = await response.json()

      if (!response.ok || data.status !== 'success') {
        throw new Error(data.detail || 'Erreur lors du chargement des statistiques par terminal')
      }

      return data.data || []
    } catch (error) {
      console.error('Erreur fetchTerminalStats:', error)
      messageType.value = 'error'
      message.value = error.message
      return []
    }
  }

  return {
    file,
    importDate,
    loading,
    uploadProgress,
    message,
    messageType,
    importStats,
    selectFile,
    setImportDate,
    setApiUrl,
    uploadFile,
    fetchStats,
    fetchTransactions,
    fetchLastLocalTime,   // <-- ajouter
    fetchTerminalStats,
    lastLocalTime,    
    clearMessage
    
  }
}
