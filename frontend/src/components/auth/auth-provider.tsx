"use client";

import {
  createContext,
  useContext,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { useQueryClient } from "@tanstack/react-query";
import {
  GoogleAuthProvider,
  createUserWithEmailAndPassword,
  onAuthStateChanged,
  sendPasswordResetEmail,
  signInWithEmailAndPassword,
  signInWithPopup,
  signOut as firebaseSignOut,
  updateProfile,
  type User as FirebaseUser,
} from "firebase/auth";
import { apiGet, apiPatch, apiPost, registerTokenGetter } from "@/lib/api";
import type { Profile } from "@/lib/api-types";
import { getFirebaseAuth, isFirebaseConfigured } from "@/lib/firebase";

interface ProfileDto {
  id: string;
  email: string | null;
  display_name: string | null;
  photo_url: string | null;
  provider: string | null;
  email_verified: boolean;
  created_at: string;
  last_login_at: string | null;
}

function toProfile(dto: ProfileDto): Profile {
  return {
    id: dto.id,
    email: dto.email,
    displayName: dto.display_name,
    photoUrl: dto.photo_url,
    provider: dto.provider,
    emailVerified: dto.email_verified,
    createdAt: dto.created_at,
    lastLoginAt: dto.last_login_at,
  };
}

function getInitials(name: string) {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return "AX";
  const first = parts[0][0] ?? "";
  const second = parts[1]?.[0] ?? parts[0][1] ?? "";
  return (first + second).toUpperCase();
}

interface AuthContextValue {
  user: FirebaseUser | null;
  profile: Profile | null;
  loading: boolean;
  displayName: string;
  email: string;
  photoUrl: string | null;
  initials: string;
  firstName: string;
  signIn: (email: string, password: string) => Promise<void>;
  signUp: (name: string, email: string, password: string) => Promise<void>;
  signInWithGoogle: () => Promise<void>;
  sendPasswordReset: (email: string) => Promise<void>;
  updateDisplayName: (name: string) => Promise<void>;
  signOut: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const [user, setUser] = useState<FirebaseUser | null>(null);
  const [profile, setProfile] = useState<Profile | null>(null);
  // If Firebase isn't configured there is nothing to wait for.
  const [loading, setLoading] = useState(isFirebaseConfigured);
  // True while an explicit sign-in or sign-up runs (it loads the profile itself).
  const syncing = useRef(false);

  useEffect(() => {
    if (!isFirebaseConfigured) return;
    const auth = getFirebaseAuth();

    registerTokenGetter(
      async (forceRefresh = false) => (await auth.currentUser?.getIdToken(forceRefresh)) ?? null
    );

    const unsubscribe = onAuthStateChanged(auth, (firebaseUser) => {
      setUser(firebaseUser);
      setLoading(false);

      if (!firebaseUser) {
        setProfile(null);
        return;
      }
      if (syncing.current) return; // an explicit sign-in loads the profile itself
      // Restore the profile on page load.
      apiGet<ProfileDto>("/users/me")
        .then((dto) => setProfile(toProfile(dto)))
        .catch(() => {
          // Non-fatal: the Firebase user is still signed in.
        });
    });

    return () => {
      unsubscribe();
      registerTokenGetter(null);
    };
  }, []);

  async function syncProfile(displayName?: string) {
    try {
      const dto = await apiPost<ProfileDto>(
        "/auth/sync",
        displayName ? { display_name: displayName } : undefined
      );
      setProfile(toProfile(dto));
    } catch {
      // Non-fatal: the account is created in Firebase; the profile loads on the next request.
    }
  }

  async function withSyncing(action: () => Promise<void>) {
    syncing.current = true;
    try {
      await action();
    } finally {
      syncing.current = false;
    }
  }

  async function signIn(email: string, password: string) {
    await withSyncing(async () => {
      await signInWithEmailAndPassword(getFirebaseAuth(), email, password);
      await syncProfile();
    });
  }

  async function signUp(name: string, email: string, password: string) {
    await withSyncing(async () => {
      const cred = await createUserWithEmailAndPassword(getFirebaseAuth(), email, password);
      try {
        await updateProfile(cred.user, { displayName: name });
      } catch {
        // Not critical. The name is also saved in our own database below.
      }
      await syncProfile(name);
    });
  }

  async function signInWithGoogle() {
    await withSyncing(async () => {
      await signInWithPopup(getFirebaseAuth(), new GoogleAuthProvider());
      await syncProfile();
    });
  }

  async function sendPasswordReset(email: string) {
    await sendPasswordResetEmail(getFirebaseAuth(), email);
  }

  async function updateDisplayName(name: string) {
    const dto = await apiPatch<ProfileDto>("/users/me", { display_name: name });
    setProfile(toProfile(dto));
    try {
      if (user) await updateProfile(user, { displayName: name });
    } catch {
      // Not critical: our own database is the source of truth for the display name.
    }
  }

  async function signOut() {
    await firebaseSignOut(getFirebaseAuth());
    setProfile(null);
    queryClient.clear();
  }

  const email = user?.email ?? profile?.email ?? "";
  const displayName =
    profile?.displayName || user?.displayName || (email ? email.split("@")[0] : "");
  const photoUrl = profile?.photoUrl ?? user?.photoURL ?? null;

  return (
    <AuthContext.Provider
      value={{
        user,
        profile,
        loading,
        displayName,
        email,
        photoUrl,
        initials: getInitials(displayName),
        firstName: displayName.trim().split(/\s+/)[0] ?? "",
        signIn,
        signUp,
        signInWithGoogle,
        sendPasswordReset,
        updateDisplayName,
        signOut,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside <AuthProvider>");
  return ctx;
}
