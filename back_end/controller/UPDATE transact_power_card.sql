-- 1. Ajouter la colonne, NULL autorisé
ALTER TABLE users ADD COLUMN email VARCHAR(255) NULL AFTER username;

-- 2. Donner un email provisoire et unique aux utilisateurs existants
UPDATE users
SET email = CONCAT('user', id, '@example.invalid')
WHERE email IS NULL;

-- 3. Rendre la colonne obligatoire et unique
ALTER TABLE users
  MODIFY email VARCHAR(255) NOT NULL,
  ADD UNIQUE KEY uk_users_email (email);