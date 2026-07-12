import { Navbar } from "@/components/Navbar";

export function HomePage() {
  return (
    <div className="min-h-screen bg-background">
      <Navbar />
      <main className="flex flex-1 items-center justify-center px-4 py-16">
        <p className="text-base text-foreground">This is the homepage</p>
      </main>
    </div>
  );
}
