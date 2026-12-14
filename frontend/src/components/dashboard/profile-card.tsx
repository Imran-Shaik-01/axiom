"use client";

import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { toast } from "sonner";
import { KeyRound, Loader2 } from "lucide-react";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { FieldError } from "@/components/auth/field-error";
import { useAuth } from "@/components/auth/auth-provider";
import { ApiError } from "@/lib/api";

const schema = z.object({
  name: z.string().trim().min(2, "Enter your full name").max(80, "Name is too long"),
});

type FormValues = z.infer<typeof schema>;

const providerLabels: Record<string, string> = {
  password: "Email and password",
  "google.com": "Google",
};

export function ProfileCard() {
  const { profile, displayName, email, photoUrl, initials, updateDisplayName, sendPasswordReset } =
    useAuth();
  const [saving, setSaving] = useState(false);
  const [sendingReset, setSendingReset] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors, isDirty },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    values: { name: displayName },
  });

  const provider = profile?.provider ?? null;
  const memberSince = profile?.createdAt
    ? new Date(profile.createdAt).toLocaleDateString(undefined, {
        year: "numeric",
        month: "long",
        day: "numeric",
      })
    : null;

  async function onSubmit(values: FormValues) {
    setSaving(true);
    try {
      await updateDisplayName(values.name);
      toast.success("Profile updated");
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : "Could not update your profile.");
    } finally {
      setSaving(false);
    }
  }

  async function onSendReset() {
    if (!email) return;
    setSendingReset(true);
    try {
      await sendPasswordReset(email);
      toast.success("Password reset email sent", { description: `Check ${email} for the link.` });
    } catch {
      toast.error("Could not send the reset email. Please try again.");
    } finally {
      setSendingReset(false);
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Profile</CardTitle>
        <CardDescription>Your personal account details.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-6">
        <div className="flex items-center gap-4">
          <Avatar className="size-16">
            {photoUrl && <AvatarImage src={photoUrl} alt="" referrerPolicy="no-referrer" />}
            <AvatarFallback className="bg-brand-gradient text-lg font-semibold text-white">
              {initials}
            </AvatarFallback>
          </Avatar>
          <div className="min-w-0">
            <p className="truncate font-medium">{displayName || "Your account"}</p>
            <p className="truncate text-sm text-muted-foreground">{email}</p>
          </div>
        </div>

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-2">
              <Label htmlFor="profile-name">Full name</Label>
              <Input
                id="profile-name"
                autoComplete="name"
                aria-invalid={!!errors.name}
                {...register("name")}
              />
              <FieldError message={errors.name?.message} />
            </div>
            <div className="space-y-2">
              <Label htmlFor="profile-email">Email</Label>
              <Input id="profile-email" value={email} disabled readOnly />
              <p className="text-xs text-muted-foreground">Your email can&apos;t be changed here.</p>
            </div>
          </div>

          <Button
            type="submit"
            disabled={saving || !isDirty}
            className="bg-brand-gradient text-white hover:opacity-90"
          >
            {saving && <Loader2 className="size-4 animate-spin" />}
            {saving ? "Saving…" : "Save changes"}
          </Button>
        </form>

        <div className="space-y-4 border-t pt-6">
          <div className="flex flex-wrap items-center gap-x-6 gap-y-2 text-sm">
            <span className="flex items-center gap-2">
              <span className="text-muted-foreground">Sign-in method</span>
              <Badge variant="secondary">
                {provider ? (providerLabels[provider] ?? provider) : "Unknown"}
              </Badge>
            </span>
            {memberSince && (
              <span className="flex items-center gap-2">
                <span className="text-muted-foreground">Member since</span>
                <span className="font-medium">{memberSince}</span>
              </span>
            )}
          </div>

          {provider === "password" && (
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border bg-muted/30 p-4">
              <div>
                <p className="text-sm font-medium">Password</p>
                <p className="text-sm text-muted-foreground">
                  We&apos;ll email you a link to choose a new password.
                </p>
              </div>
              <Button variant="outline" onClick={onSendReset} disabled={sendingReset}>
                {sendingReset ? (
                  <Loader2 className="size-4 animate-spin" />
                ) : (
                  <KeyRound className="size-4" />
                )}
                Send reset email
              </Button>
            </div>
          )}

          {provider === "google.com" && (
            <p className="rounded-xl border bg-muted/30 p-4 text-sm text-muted-foreground">
              You sign in with Google, so your password is managed in your Google account.
            </p>
          )}
        </div>
      </CardContent>
    </Card>
  );
}
