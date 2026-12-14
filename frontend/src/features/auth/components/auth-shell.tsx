import { Icons } from '@/components/icons';
import Link from 'next/link';

export function AuthShell({
  title,
  description,
  children
}: {
  title: string;
  description: string;
  children: React.ReactNode;
}) {
  return (
    <div className='relative grid min-h-dvh lg:grid-cols-2'>
      <div className='bg-sidebar text-sidebar-foreground relative hidden flex-col justify-between p-10 lg:flex'>
        <div className='flex items-center gap-2 text-lg font-medium'>
          <Icons.logo className='size-6' />
          Murshid
        </div>
        <blockquote className='max-w-md space-y-3'>
          <p className='text-2xl leading-snug font-medium text-balance'>
            Ask the company knowledge base and keep every answer tied to its source.
          </p>
          <footer className='text-sidebar-foreground/70 text-sm'>
            Workspaces, documents, and cited RAG chat in one dashboard.
          </footer>
        </blockquote>
      </div>
      <div className='flex items-center justify-center p-6'>
        <div className='flex w-full max-w-md flex-col gap-6'>
          <div className='space-y-2'>
            <Link href='/' className='text-muted-foreground text-sm lg:hidden'>
              Murshid
            </Link>
            <h1 className='text-2xl font-semibold tracking-tight'>{title}</h1>
            <p className='text-muted-foreground text-sm'>{description}</p>
          </div>
          {children}
        </div>
      </div>
    </div>
  );
}
