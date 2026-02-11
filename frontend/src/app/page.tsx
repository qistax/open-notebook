'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'
import { formatDistanceToNow } from 'date-fns'
import {
  Plus,
  Book,
  Mic,
  FileText,
  Clock,
  ArrowRight,
  Loader2,
  Search
} from 'lucide-react'

import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { useNotebooks } from '@/lib/hooks/use-notebooks'
import { useCreateDialogs } from '@/lib/hooks/use-create-dialogs'
import { useAuth } from '@/lib/hooks/use-auth'

export default function DashboardPage() {
  const { user } = useAuth() as any // Type assertion if user not in interface, checking auth hook mainly
  const { data: notebooks, isLoading } = useNotebooks()
  const { openSourceDialog, openNotebookDialog, openPodcastDialog } = useCreateDialogs()
  const [greeting, setGreeting] = useState('Welcome back')

  useEffect(() => {
    const hour = new Date().getHours()
    if (hour < 12) setGreeting('Good morning')
    else if (hour < 18) setGreeting('Good afternoon')
    else setGreeting('Good evening')
  }, [])

  // Quick stats
  const notebookCount = notebooks?.length || 0
  const recentNotebooks = notebooks?.slice(0, 5) || []

  if (isLoading) {
    return (
      <div className="flex h-full w-full items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    )
  }

  return (
    <div className="flex-1 space-y-8 p-8 pt-6 h-screen overflow-y-auto bg-background/50 backdrop-blur-3xl">
      <div className="flex items-center justify-between space-y-2">
        <div className="space-y-1 animate-fade-in">
          <h2 className="text-4xl font-extrabold tracking-tight bg-clip-text text-transparent bg-gradient-to-r from-primary to-purple-400">
            {greeting}
          </h2>
          <p className="text-muted-foreground text-lg">
            Your research command center.
          </p>
        </div>
      </div>

      <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-4">
        {/* Quick Actions Card */}
        <Card className="col-span-2 row-span-2 bg-gradient-to-br from-card/80 to-card/30 backdrop-blur-xl border-white/10 shadow-xl overflow-hidden group">
          <div className="absolute inset-0 bg-gradient-to-r from-primary/5 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-500" />
          <CardHeader>
            <CardTitle className="text-2xl">Quick Actions</CardTitle>
            <CardDescription className="text-base">Launch into productivity</CardDescription>
          </CardHeader>
          <CardContent className="grid gap-6 md:grid-cols-2 p-6">
            <Button variant="outline" className="h-32 flex-col gap-4 border-2 hover:border-primary/50 hover:bg-primary/5 hover:scale-[1.02] transition-all duration-300 group/btn" onClick={openNotebookDialog}>
              <div className="p-3 rounded-full bg-primary/10 group-hover/btn:bg-primary group-hover/btn:text-white transition-colors">
                <Book className="h-8 w-8" />
              </div>
              <span className="text-lg font-medium">New Notebook</span>
            </Button>
            <Button variant="outline" className="h-32 flex-col gap-4 border-2 hover:border-primary/50 hover:bg-primary/5 hover:scale-[1.02] transition-all duration-300 group/btn" onClick={openSourceDialog}>
              <div className="p-3 rounded-full bg-blue-500/10 text-blue-500 group-hover/btn:bg-blue-500 group-hover/btn:text-white transition-colors">
                <FileText className="h-8 w-8" />
              </div>
              <span className="text-lg font-medium">Add Source</span>
            </Button>
            <Button variant="outline" className="h-32 flex-col gap-4 border-2 hover:border-primary/50 hover:bg-primary/5 hover:scale-[1.02] transition-all duration-300 group/btn col-span-2" onClick={openPodcastDialog}>
              <div className="p-3 rounded-full bg-purple-500/10 text-purple-500 group-hover/btn:bg-purple-500 group-hover/btn:text-white transition-colors">
                <Mic className="h-8 w-8" />
              </div>
              <div className="flex flex-col items-center">
                <span className="text-lg font-medium">Generate Podcast</span>
                <span className="text-xs text-muted-foreground">Turn your notes into audio</span>
              </div>
            </Button>
          </CardContent>
        </Card>

        {/* Stats Card */}
        <Card className="bg-card/50 backdrop-blur-lg border-white/5 hover:bg-card/80 transition-colors">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Total Notebooks
            </CardTitle>
            <Book className="h-4 w-4 text-primary" />
          </CardHeader>
          <CardContent>
            <div className="text-4xl font-bold tracking-tighter">{notebookCount}</div>
            <p className="text-xs text-muted-foreground mt-1">
              {notebookCount === 0 ? 'Start your journey' : 'Active Projects'}
            </p>
            <div className="mt-4 h-1 w-full bg-primary/10 rounded-full overflow-hidden">
              <div className="h-full bg-primary w-2/3 rounded-full" />
            </div>
          </CardContent>
        </Card>

        {/* Search Card */}
        <Card className="bg-card/50 backdrop-blur-lg border-white/5 hover:bg-card/80 transition-colors">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Explore
            </CardTitle>
            <Search className="h-4 w-4 text-primary" />
          </CardHeader>
          <CardContent className="flex flex-col justify-between h-[120px]">
            <div className="text-sm text-foreground/80">
              Dive into your knowledge base.
            </div>
            <Link href="/search" className="w-full">
              <Button className="w-full bg-primary/10 text-primary hover:bg-primary hover:text-white transition-all">
                Search Now
              </Button>
            </Link>
          </CardContent>
        </Card>

        {/* Recent Activity (Expanded) */}
        <Card className="col-span-2 md:col-span-2 row-span-2 bg-card/60 backdrop-blur-xl border-white/10">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Clock className="h-5 w-5 text-primary" />
              Recent Activity
            </CardTitle>
            <CardDescription>
              Your latest work
            </CardDescription>
          </CardHeader>
          <CardContent>
            {recentNotebooks.length === 0 ? (
              <div className="flex flex-col items-center justify-center h-[200px] text-center text-muted-foreground/50 border-2 border-dashed rounded-xl">
                <Book className="h-10 w-10 mb-2 opacity-50" />
                <p>No activity yet.</p>
              </div>
            ) : (
              <div className="space-y-3">
                {recentNotebooks.map((notebook: any, i: number) => (
                  <div
                    key={notebook.id}
                    className="group flex items-center justify-between p-3 rounded-xl hover:bg-white/5 border border-transparent hover:border-white/10 transition-all duration-200 cursor-pointer"
                    style={{ animationDelay: `${i * 100}ms` }}
                  >
                    <div className="flex items-center gap-4">
                      <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary/10 text-primary group-hover:bg-primary group-hover:text-white transition-colors">
                        <Book className="h-5 w-5" />
                      </div>
                      <div className="space-y-1">
                        <Link href={`/notebooks/${notebook.id}`} className="block font-medium leading-none group-hover:text-primary transition-colors">
                          {notebook.name}
                        </Link>
                        <p className="text-xs text-muted-foreground line-clamp-1 group-hover:text-muted-foreground/80">
                          {notebook.description || 'No description'}
                        </p>
                      </div>
                    </div>
                    <div className="text-xs font-mono text-muted-foreground/60">
                      {formatDistanceToNow(new Date(notebook.updated), { addSuffix: true })}
                    </div>
                  </div>
                ))}
              </div>
            )}
            {/* View All Overlay Hint */}
            {notebookCount > 5 && (
              <div className="mt-4 pt-4 border-t border-border/50 text-center">
                <Link href="/notebooks" className="text-xs text-muted-foreground hover:text-primary transition-colors">
                  View all notebooks
                </Link>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
