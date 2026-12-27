import Link from "next/link";

export default function Home() {
  return (
    <main>
      <h1>AdvisorOne</h1>
      <Link href="/workspaces" prefetch={false}>
        Quote workspaces
      </Link>
    </main>
  );
}
