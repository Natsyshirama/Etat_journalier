# Manuel utilisateur

## 1. Connexion et inscription

### 1.1 Se connecter

1. Ouvrir la page de connexion et sélectionner l'onglet **Se connecter**.
2. Saisir son matricule.
3. Saisir son mot de passe.
4. Cliquer sur **Connexion**.

Après une connexion réussie, l'application ouvre l'espace de travail. Le compte doit avoir été validé par un administrateur. Si le compte est encore en attente de validation, contacter un administrateur.

### 1.2 Créer un compte

1. Sur la page de connexion, sélectionner l'onglet **S'inscrire**.
2. Saisir un nom d'utilisateur, par exemple `1677MiAndri`.
3. Saisir un mot de passe d'au moins 8 caractères.
4. Saisir à nouveau le même mot de passe dans le champ de vérification.
5. Saisir son matricule.
6. Cliquer sur **Inscription**.

Les deux mots de passe doivent être identiques. Après l'inscription, le compte est en attente de validation par un administrateur. Une fois le compte validé, se connecter avec le matricule et le mot de passe définis lors de l'inscription.

## 2. Gestion des utilisateurs

Cette rubrique est réservée aux administrateurs. Elle permet de consulter les comptes inscrits et de gérer leur accès à l'application.

### 2.1 Consulter la liste des utilisateurs

Ouvrir la rubrique de gestion des utilisateurs. La liste affiche l'identifiant, le nom d'utilisateur, le matricule, le rôle et le statut de chaque compte. Sélectionner une ligne pour ouvrir la fiche détaillée de l'utilisateur.

### 2.2 Valider un compte

1. Ouvrir la fiche d'un compte en attente.
2. Cliquer sur **Valider l'utilisateur**.
3. Choisir le rôle à attribuer : `user` ou `admin`.
4. Saisir le mot de passe de l'administrateur connecté.
5. Cliquer sur **Confirmer**.

Le compte est alors activé et peut se connecter avec son matricule et son mot de passe.

### 2.3 Bloquer ou débloquer un compte

1. Ouvrir la fiche de l'utilisateur.
2. Cliquer sur **Bloquer l'utilisateur** ou **Débloquer l'utilisateur**, selon le statut actuel.
3. Saisir le mot de passe de l'administrateur connecté, puis cliquer sur **Confirmer**.

Un compte bloqué ne peut plus se connecter. Le déblocage rétablit son accès.

### 2.4 Réinitialiser le mot de passe

1. Ouvrir la fiche de l'utilisateur validé.
2. Cliquer sur **Réinitialiser le mot de passe**.
3. Saisir le mot de passe de l'administrateur connecté, puis cliquer sur **Confirmer**.
4. Récupérer le mot de passe temporaire affiché. Utiliser l'icône de copie si nécessaire.
5. Communiquer ce mot de passe à l'utilisateur de manière confidentielle.

### 2.5 Modifier le rôle

1. Ouvrir la fiche de l'utilisateur validé.
2. Cliquer sur **Modifier le rôle**.
3. Choisir le rôle souhaité : `user`, `admin` ou `superadmin`.
4. Saisir le mot de passe de l'administrateur connecté, puis cliquer sur **Confirmer**.

## 3. Transactions GAB et rapprochement PowerCard / T24

### 3.1 Importer les transactions T24

Cette opération est réservée aux administrateurs.

1. Ouvrir l'espace **T24**, puis l'onglet **Import**.
2. Choisir la date d'import correspondant au fichier.
3. Sélectionner le fichier CSV nommé au format `t24_YYYYMMDD.csv`.
4. Cliquer sur **Importer**.
5. Vérifier le résultat de l'import : nom du fichier, nombre de lignes importées et éventuelles erreurs.

### 3.2 Consulter les transactions T24

1. Dans l'espace **T24**, ouvrir l'onglet **Transactions**.
2. Saisir la date de début et, si nécessaire, la date de fin.
3. Cliquer sur **Charger** pour afficher les transactions de la période.
4. Utiliser le champ **Rechercher** pour retrouver une transaction par ID, PAN, RRN ou compte.
5. Pour exporter les résultats affichés, ouvrir le bouton de téléchargement et choisir **CSV** ou **Excel**.

Le tableau présente notamment le compte, le montant, la date de traitement, le PAN, le RRN et la date de saisie (`Saisi le`).

### 3.3 Consulter les différences PowerCard / T24

Avant de lancer le rapprochement, vérifier que les données PowerCard et T24 de la date ou de la période recherchée ont été importées.

1. Dans l'espace **T24**, ouvrir l'onglet **Différences**.
2. Choisir le mode **Date unique** pour une journée ou **Période** pour plusieurs jours.
3. Saisir la date de traitement ou les dates de début et de fin.
4. Cliquer sur **Charger**.
5. Examiner le type d'écart, les informations PowerCard et les correspondances T24 affichées. Une transaction peut avoir plusieurs correspondances T24.
6. Cliquer sur une référence PowerCard ou T24 pour consulter les détails de la transaction.
7. Pour conserver les résultats, utiliser le bouton de téléchargement et choisir **CSV** ou **Excel**.

## 4. PowerCard

### 4.1 Importer les transactions PowerCard

Cette opération est réservée aux administrateurs.

1. Ouvrir l'espace **PowerCard**, puis l'onglet **Import Power Card**.
2. Choisir la date d'import correspondant au fichier.
3. Sélectionner le fichier CSV nommé au format `powercard_YYYYMMDD.csv`.
4. Cliquer sur **Importer**.
5. Vérifier le nom du fichier, le nombre de lignes importées et les éventuelles erreurs affichées.

### 4.2 Consulter les statistiques PowerCard

1. Ouvrir l'espace **PowerCard**, puis l'onglet **Statistiques**.
2. Sélectionner une date dans **Filtrer par date** ou cliquer sur **Actualiser** pour charger les statistiques.
3. Consulter les statistiques par terminal (GAB) : nombre total de transactions, transactions approuvées, annulées ou autres, montant approuvé et taux de réussite.
4. Consulter également les statistiques globales et la répartition par action pour la date sélectionnée.

### 4.3 Consulter les transactions PowerCard

1. Ouvrir l'onglet **Transactions**.
2. Saisir la date de début. La date de fin est facultative pour consulter une période.
3. Cliquer sur **Charger**.
4. Affiner les résultats avec le champ **Rechercher**, le **Processing Code** ou l'**Action**.
5. Consulter les détails d'une transaction dans le tableau, notamment sa référence, son PAN, son montant, son terminal et sa date/heure locale.

### 4.4 Assigner la `processing_date` depuis T24 vers PowerCard

Cette opération met à jour les dates de traitement des transactions PowerCard à partir des données T24. Vérifier que les imports T24 et PowerCard nécessaires sont présents avant de la lancer.

1. Ouvrir l'espace **PowerCard**, puis l'onglet **Processing**.
2. Saisir la **Date début** et, si nécessaire, la **Date fin**. Sans date de fin, le traitement porte sur la date de début.
3. Vérifier attentivement la période, puis cliquer sur **Lancer**.
4. Consulter le résultat par période : dates et heures traitées, lignes dans la plage, mises à jour exactes, mises à jour automatiques et total mis à jour.
5. Vérifier les éventuels avertissements, notamment lorsqu'aucune ligne PowerCard ne correspond à la plage.

## 5. Gestion des imports

La gestion des imports permet de consulter l'historique des chargements T24 et PowerCard et, si nécessaire, de supprimer les transactions importées pour une date donnée. Les étapes pour importer un nouveau fichier sont décrites dans les sections [3.1 Importer les transactions T24](#31-importer-les-transactions-t24) et [4.1 Importer les transactions PowerCard](#41-importer-les-transactions-powercard).

### 5.1 Consulter l'historique des imports

1. Ouvrir **Gestion des imports** dans le menu de navigation.
2. Sélectionner **Imports T24** ou **Imports PowerCard**.
3. Consulter, pour chaque import, la date d'import, le nombre de lignes, les dates de début et de fin des données ainsi que la date de création de l'import.
4. Cliquer sur **Actualiser** pour recharger l'historique.

### 5.2 Supprimer un import

La suppression est réservée aux administrateurs et concerne toutes les transactions de la source choisie pour la date sélectionnée.

1. Dans l'historique T24 ou PowerCard, repérer la bonne date d'import.
2. Cliquer sur l'icône de suppression de la ligne concernée.
3. Vérifier la source et la date indiquées dans la confirmation.
4. Saisir le mot de passe de l'administrateur.
5. Cliquer sur **Supprimer** pour confirmer.

Attention : cette action supprime les transactions importées pour cette source et cette date. Vérifier soigneusement la source et la date avant de confirmer.