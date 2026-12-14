import { FirebaseError } from "firebase/app";

export function authErrorCode(error: unknown): string | null {
  return error instanceof FirebaseError ? error.code : null;
}

/** Friendly message for a sign-in error, or null when nothing should be shown. */
export function authErrorMessage(error: unknown): string | null {
  switch (authErrorCode(error)) {
    case "auth/invalid-credential":
    case "auth/invalid-login-credentials":
    case "auth/wrong-password":
    case "auth/user-not-found":
      return "Incorrect email or password.";
    case "auth/email-already-in-use":
      return "An account with this email already exists. Try logging in instead.";
    case "auth/weak-password":
      return "Choose a stronger password.";
    case "auth/invalid-email":
      return "Enter a valid email address.";
    case "auth/too-many-requests":
      return "Too many attempts. Please wait a moment and try again.";
    case "auth/network-request-failed":
      return "Network error. Check your connection and try again.";
    case "auth/user-disabled":
      return "This account has been disabled.";
    case "auth/popup-blocked":
      return "Your browser blocked the sign-in popup. Allow popups and try again.";
    case "auth/popup-closed-by-user":
    case "auth/cancelled-popup-request":
      return null; // the user closed the window on purpose
    case "auth/account-exists-with-different-credential":
      return "An account already exists with this email using a different sign-in method.";
    case "auth/operation-not-allowed":
      return "This sign-in method is not enabled yet.";
    case "auth/unauthorized-domain":
      return "This domain is not authorized for sign-in.";
    default:
      return "Something went wrong. Please try again.";
  }
}
