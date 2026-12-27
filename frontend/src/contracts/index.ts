/** Names for the generated API types. Never edit api.gen.ts; run `make contract`. */
import type { components } from "./api.gen";

type Schemas = components["schemas"];

export type Accent = Schemas["Accent"];
export type ApiErrorBody = Schemas["ErrorResponse"];

export type User = Schemas["UserRead"];
export type RegisterRequest = Schemas["RegisterRequest"];
export type RegistrationConfirm = Schemas["RegistrationConfirm"];
export type LoginRequest = Schemas["LoginRequest"];
export type PasswordResetConfirm = Schemas["PasswordResetConfirm"];

export type Phoneme = Schemas["PhonemeRead"];
export type Exercise = Schemas["ExerciseRead"];
export type ExerciseKind = Schemas["ExerciseKind"];
export type ExercisePage = Schemas["ExercisePage"];

export type Attempt = Schemas["AttemptRead"];
export type AttemptPage = Schemas["AttemptPage"];
export type GradeResult = Schemas["GradeResult"];
export type PhonemeScore = Schemas["PhonemeScore"];

export type SrsQueue = Schemas["SrsQueue"];
export type SoundProgress = Schemas["SoundProgress"];
export type Progress = Schemas["ProgressRead"];
export type DayActivity = Schemas["DayActivity"];

export type { Recorder } from "./recorder";
export type { AudioClip, Player } from "./player";
