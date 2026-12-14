'use client';

import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { FieldGroup } from '@/components/ui/field';
import { useAppForm } from '@/lib/form';
import { LoadingButton } from '@/components/ui/loading-button';
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetFooter,
  SheetHeader,
  SheetTitle
} from '@/components/ui/sheet';
import { Icons } from '@/components/icons';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { userMutations, userQueries } from '../api/queries';
import type { User } from '../api/types';
import { toast } from 'sonner';
import { addMemberSchema } from '../schemas/user';
import { ROLE_OPTIONS } from './users-table/options';

interface UserFormSheetProps {
  user?: User;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export function UserFormSheet({ user, open, onOpenChange }: UserFormSheetProps) {
  const isEdit = !!user;
  const queryClient = useQueryClient();

  const createMutation = useMutation({
    ...userMutations.create(),
    onSuccess: () => {
      toast.success('Member added');
      onOpenChange(false);
      form.reset();
    },
    onError: (error) =>
      toast.error(error instanceof Error ? error.message : "Couldn't add member. Try again."),
    onSettled: () => {
      void queryClient.invalidateQueries({ queryKey: userQueries.all() });
      void queryClient.invalidateQueries({ queryKey: ['workspaces'] });
    }
  });

  const updateMutation = useMutation({
    ...userMutations.update(),
    onSuccess: () => {
      toast.success('Role updated');
      onOpenChange(false);
    },
    onError: (error) =>
      toast.error(error instanceof Error ? error.message : "Couldn't update role. Try again."),
    onSettled: () => {
      void queryClient.invalidateQueries({ queryKey: userQueries.all() });
      void queryClient.invalidateQueries({ queryKey: ['workspaces'] });
    }
  });

  const form = useAppForm({
    defaultValues: {
      email: user?.email ?? '',
      role: user?.role ?? 'member'
    },
    validators: {
      onSubmit: addMemberSchema
    },
    onSubmit: async ({ value }) => {
      if (isEdit && user) {
        await updateMutation.mutateAsync({ id: user.id, values: { role: value.role } });
        return;
      }
      await createMutation.mutateAsync({ email: value.email, role: value.role });
    }
  });

  const isPending = createMutation.isPending || updateMutation.isPending;

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent className='flex flex-col'>
        <SheetHeader>
          <SheetTitle>{isEdit ? 'Change role' : 'Add member'}</SheetTitle>
          <SheetDescription>
            {isEdit
              ? 'Workspace roles are Admin, Manager, and Member.'
              : 'Add a registered Murshid user to this workspace by email.'}
          </SheetDescription>
        </SheetHeader>

        <div className='flex-1 overflow-auto'>
          <form
            id='user-form-sheet'
            className='space-y-4 p-4 md:p-4'
            onSubmit={(event) => {
              event.preventDefault();
              void form.handleSubmit();
            }}
          >
            <FieldGroup>
              {isEdit ? (
                <div className='flex flex-col gap-1'>
                  <p className='text-sm font-medium'>{user?.full_name}</p>
                  <p className='text-muted-foreground text-sm'>{user?.email}</p>
                </div>
              ) : (
                <form.AppField
                  name='email'
                  children={(field) => (
                    <field.TextField
                      label='Email'
                      required
                      type='email'
                      placeholder='colleague@example.com'
                    />
                  )}
                />
              )}

              <form.AppField
                name='role'
                children={(field) => (
                  <field.SelectField
                    label='Role'
                    required
                    options={ROLE_OPTIONS}
                    placeholder='Select role'
                  />
                )}
              />
            </FieldGroup>
          </form>
        </div>

        <SheetFooter>
          <Button type='button' variant='outline' onClick={() => onOpenChange(false)}>
            Cancel
          </Button>
          <LoadingButton loading={isPending} type='submit' form='user-form-sheet'>
            {isEdit ? 'Save role' : 'Add member'}
          </LoadingButton>
        </SheetFooter>
      </SheetContent>
    </Sheet>
  );
}

export function UserFormSheetTrigger() {
  const [open, setOpen] = useState(false);

  return (
    <>
      <Button onClick={() => setOpen(true)}>
        <Icons.add className='mr-2 h-4 w-4' /> Add member
      </Button>
      <UserFormSheet open={open} onOpenChange={setOpen} />
    </>
  );
}
