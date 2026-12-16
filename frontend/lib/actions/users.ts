"use server";

import { refresh, revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { failure, type ActionResult } from "@/lib/actions/result";
import {
  changeUserPassword,
  createUser,
  deleteUser,
  demoteUser,
  disableUser,
  enableUser,
  promoteUser,
  removeSubscription,
  setSubscription,
  updateUser,
  type User,
} from "@/lib/api/users";
import {
  passwordSchema,
  subscriptionSchema,
  userCreateSchema,
  userDetailsSchema,
  type SubscriptionInput,
  type UserCreateInput,
} from "@/lib/validation/users";

/** Actualiza la lista, el detalle e Inicio (cifras de suscriptores). */
function refreshUsers(id?: string) {
  revalidatePath("/usuarios");
  if (id) revalidatePath(`/usuarios/${id}`);
  revalidatePath("/");
  refresh();
}

function invalid(message: string): { ok: false; error: string } {
  return { ok: false, error: message };
}

/** Crea el usuario y lleva a su detalle. */
export async function createUserAction(input: UserCreateInput): Promise<ActionResult> {
  const parsed = userCreateSchema.safeParse(input);
  if (!parsed.success) return invalid(parsed.error.issues[0].message);
  const { name, email, role, password, receivesEmail, subscription } = parsed.data;

  let user: User;
  try {
    user = await createUser({
      name,
      email,
      role,
      password: role === "admin" ? password : null,
      subscription:
        role === "subscriber" || receivesEmail ? subscriptionSchema.parse(subscription) : null,
    });
  } catch (error) {
    return failure(error, { 409: "Ya existe un usuario con ese correo." });
  }

  refreshUsers();
  redirect(`/usuarios/${user.id}`);
}

export async function updateUserAction(
  id: string,
  input: { name: string; email: string },
): Promise<ActionResult> {
  const parsed = userDetailsSchema.safeParse(input);
  if (!parsed.success) return invalid(parsed.error.issues[0].message);
  try {
    await updateUser(id, parsed.data);
  } catch (error) {
    return failure(error, { 409: "Ya existe un usuario con ese correo." });
  }
  refreshUsers(id);
  return { ok: true, data: undefined };
}

export async function setSubscriptionAction(
  id: string,
  input: SubscriptionInput,
): Promise<ActionResult> {
  const parsed = subscriptionSchema.safeParse(input);
  if (!parsed.success) return invalid(parsed.error.issues[0].message);
  try {
    await setSubscription(id, parsed.data);
  } catch (error) {
    return failure(error);
  }
  refreshUsers(id);
  return { ok: true, data: undefined };
}

/** Acciones de un clic: activar, pausar, degradar y quitar la suscripción. */
const SIMPLE_ACTIONS = {
  enable: enableUser,
  disable: disableUser,
  demote: demoteUser,
  removeSubscription,
} as const;

export type SimpleUserAction = keyof typeof SIMPLE_ACTIONS;

export async function simpleUserAction(id: string, action: SimpleUserAction): Promise<ActionResult> {
  const call = SIMPLE_ACTIONS[action];
  if (!call) return invalid("Acción desconocida.");
  try {
    await call(id);
  } catch (error) {
    return failure(error);
  }
  refreshUsers(id);
  return { ok: true, data: undefined };
}

/** Promover a administrador o cambiar la contraseña de otro administrador. */
export async function passwordUserAction(
  id: string,
  action: "promote" | "password",
  password: string,
): Promise<ActionResult> {
  const parsed = passwordSchema.safeParse(password);
  if (!parsed.success) return invalid(parsed.error.issues[0].message);
  try {
    if (action === "promote") await promoteUser(id, parsed.data);
    else await changeUserPassword(id, parsed.data);
  } catch (error) {
    return failure(error);
  }
  refreshUsers(id);
  return { ok: true, data: undefined };
}

export async function deleteUserAction(id: string): Promise<ActionResult> {
  try {
    await deleteUser(id);
  } catch (error) {
    return failure(error);
  }
  refreshUsers();
  redirect("/usuarios");
}
