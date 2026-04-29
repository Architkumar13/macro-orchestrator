package api

// UserContextKeyForTesting exposes the unexported userKey so external test
// packages can inject a userID into request contexts without depending on
// a real JWT.
func UserContextKeyForTesting() any { return userKey }
