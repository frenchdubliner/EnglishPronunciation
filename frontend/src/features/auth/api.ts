import type {
  Accent,
  LoginRequest,
  PasswordResetConfirm,
  RegisterRequest,
  RegistrationConfirm,
} from "@/contracts";
import { api, unwrap } from "@/lib/api-client";

/** Sends a verification email. The account exists only after confirmRegistration. */
export const register = (body: RegisterRequest) =>
  unwrap(api.POST("/api/v1/auth/register", { body }));

export const confirmRegistration = (body: RegistrationConfirm) =>
  unwrap(api.POST("/api/v1/auth/register/confirm", { body }));

export const login = (body: LoginRequest) => unwrap(api.POST("/api/v1/auth/login", { body }));

export const logout = () => unwrap(api.POST("/api/v1/auth/logout"));

export const getMe = () => unwrap(api.GET("/api/v1/auth/me"));

export const setTargetAccent = (target_accent: Accent) =>
  unwrap(api.PATCH("/api/v1/auth/me", { body: { target_accent } }));

/** Succeeds whether or not the account exists. */
export const requestPasswordReset = (email: string) =>
  unwrap(api.POST("/api/v1/auth/password-reset", { body: { email } }));

export const confirmPasswordReset = (body: PasswordResetConfirm) =>
  unwrap(api.POST("/api/v1/auth/password-reset/confirm", { body }));
