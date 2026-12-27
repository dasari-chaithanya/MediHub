"use client";

import React, { useState, useEffect, useCallback, useRef } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { AlertCircle, ArrowRightLeft, ChevronLeft, ChevronRight, Clock, ScanLine, Search, X } from "lucide-react";
import { fetchMedicines } from "@/lib/api";
import { cn, errorMessage } from "@/lib/utils";
import { MedicineKind, PaginatedMedicinesResponse } from "@/types/medicine";
import CabinetTile from "@/components/cabinet/CabinetTile";
import { KINDS } from "@/components/medidex/form-look";
import { MedicineCard } from "@/components/medidex/MedicineCard";
import { MedicineArt } from "@/components/art/page-art";
import { Button } from "@/components/ui/button";
import { Chip } from "@/components/ui/chip";
import { heroButton, heroButtonQuiet, heroInput, PageHero } from "@/components/ui/page-hero";

const RECENT_SEARCHES_STORAGE_KEY = "ayuva_medidex_recent_searches";

const PAGE_SIZE = 18;

function readRecentSearches(): string[] {
  try {
    const parsed = JSON.parse(localStorage.getItem(RECENT_SEARCHES_STORAGE_KEY) || "[]");
    return Array.isArray(parsed) ? parsed.filter((t) => typeof t === "string").slice(0, 6) : [];
  } catch {
    return [];
  }
}

export default function MediDexPage() {
  const query = useSearchParams().get("q") || "";
  // The key makes a search from the header work while this page is already open
  return <MediDex key={query} initialQuery={query} />;
}

function MediDex({ initialQuery }: { initialQuery: string }) {
  const router = useRouter();

  const [searchInput, setSearchInput] = useState(initialQuery);
  const [activeQuery, setActiveQuery] = useState(initialQuery);
  const [currentPage, setCurrentPage] = useState(1);
  const [kind, setKind] = useState<MedicineKind | null>(null);

  const [data, setData] = useState<PaginatedMedicinesResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [recentSearches, setRecentSearches] = useState<string[]>(readRecentSearches);

  // Save a recent search term
  const saveRecentSearch = useCallback((term: string) => {
    const trimmed = term.trim();
    if (!trimmed) return;
    setRecentSearches((prev) => {
      const filtered = prev.filter((t) => t.toLowerCase() !== trimmed.toLowerCase());
      const updated = [trimmed, ...filtered].slice(0, 6);
      try {
        localStorage.setItem(RECENT_SEARCHES_STORAGE_KEY, JSON.stringify(updated));
      } catch (e) {
        console.error("Failed to save recent search:", e);
      }
      return updated;
    });
  }, []);

  // Clear all recent searches
  const clearRecentSearches = () => {
    setRecentSearches([]);
    try {
      localStorage.removeItem(RECENT_SEARCHES_STORAGE_KEY);
    } catch (e) {
      console.error("Failed to clear recent searches:", e);
    }
  };

  // Search when the query or page changes. An older reply that arrives late is dropped.
  const [attempt, setAttempt] = useState(0);
  const wanted = `${activeQuery}|${kind}|${currentPage}|${attempt}`;
  const [finished, setFinished] = useState<string | null>(null);
  const isLoading = finished !== wanted;

  useEffect(() => {
    let isCurrent = true;
    fetchMedicines({ search: activeQuery.trim() || undefined, kind, page: currentPage, limit: PAGE_SIZE })
      .then((response) => {
        if (!isCurrent) return;
        setData(response);
        setError(null);
        setFinished(wanted);
      })
      .catch((err) => {
        if (!isCurrent) return;
        setError(errorMessage(err, "Unable to load medicines. Please try again."));
        setFinished(wanted);
      });
    return () => {
      isCurrent = false;
    };
  }, [activeQuery, kind, currentPage, wanted]);

  // Debounced auto-search as user types
  const debounceTimerRef = useRef<NodeJS.Timeout | null>(null);
  const resultsRef = useRef<HTMLDivElement>(null);

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = e.target.value;
    setSearchInput(val);

    if (debounceTimerRef.current) {
      clearTimeout(debounceTimerRef.current);
    }

    debounceTimerRef.current = setTimeout(() => {
      setActiveQuery(val);
      setCurrentPage(1);
      if (val.trim()) {
        saveRecentSearch(val.trim());
      }
    }, 450);
  };

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (debounceTimerRef.current) {
      clearTimeout(debounceTimerRef.current);
    }
    setActiveQuery(searchInput);
    setCurrentPage(1);
    if (searchInput.trim()) {
      saveRecentSearch(searchInput.trim());
    }
  };

  const handleChipClick = (term: string) => {
    setSearchInput(term);
    setActiveQuery(term);
    setCurrentPage(1);
    saveRecentSearch(term);
  };

  const handleClearSearch = () => {
    setSearchInput("");
    setActiveQuery("");
    setCurrentPage(1);
  };

  const goToPage = (page: number) => {
    setCurrentPage(page);
    // Back to the first result
    resultsRef.current?.scrollIntoView({ block: "start" });
  };

  const totalPages = data?.total_pages || 1;
  const totalCount = data?.total || 0;

  // Five page numbers around the current one
  const firstPage = Math.max(1, Math.min(currentPage - 2, totalPages - 4));
  const pageNumbers = Array.from({ length: Math.min(5, totalPages) }, (_, i) => firstPage + i);

  return (
    <div className="mx-auto max-w-6xl space-y-6 pb-12">
      <PageHero title="MediDex" text="Search 1,000+ Indian medicines, or scan the strip in your hand." art={<MedicineArt />}>
        <div className="space-y-3">
          <form onSubmit={handleSearchSubmit} role="search" className="relative">
            <Search className="pointer-events-none absolute left-4 top-1/2 h-5 w-5 -translate-y-1/2 text-brand" />
            <input
              type="text"
              aria-label="Search medicines"
              placeholder="Name or ingredient"
              value={searchInput}
              onChange={handleInputChange}
              className={cn(heroInput, "pl-12 pr-12")}
            />
            {searchInput && (
              <button
                type="button"
                onClick={handleClearSearch}
                aria-label="Clear search"
                className="absolute right-2 top-1/2 flex h-9 w-9 -translate-y-1/2 cursor-pointer items-center justify-center rounded-full text-text-secondary hover:bg-surface-hover"
              >
                <X className="h-4 w-4" />
              </button>
            )}
          </form>
          <div className="flex flex-wrap gap-3">
            <Link href="/medidex/scan" className={heroButton}>
              <ScanLine className="h-4 w-4" /> Scan a strip
            </Link>
            <Link href="/medidex/compare" className={heroButtonQuiet}>
              <ArrowRightLeft className="h-4 w-4" /> Compare two
            </Link>
          </div>
        </div>
      </PageHero>

      {/* A search is about the results, so the cabinet makes room for them */}
      {!activeQuery && <CabinetTile />}

      {recentSearches.length > 0 && !activeQuery && (
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-bold text-text-primary">Your recent searches</h2>
            <button onClick={clearRecentSearches} className="cursor-pointer text-sm font-semibold text-brand hover:underline">
              Clear
            </button>
          </div>
          <div className="flex flex-wrap gap-2">
            {recentSearches.map((term) => (
              <Chip key={term} onClick={() => handleChipClick(term)}>
                <Clock className="h-3.5 w-3.5" /> {term}
              </Chip>
            ))}
          </div>
        </div>
      )}

      <div ref={resultsRef} className="flex scroll-mt-4 items-baseline justify-between gap-4 pt-2">
        <h2 className="text-xl font-extrabold tracking-tight text-text-primary">
          {activeQuery ? <>Results for &ldquo;{activeQuery}&rdquo;</> : "All medicines"}
        </h2>
        <p role="status" className="shrink-0 text-sm font-medium text-text-secondary">
          {isLoading ? "Searching…" : !error && `${totalCount.toLocaleString("en-IN")} ${totalCount === 1 ? "medicine" : "medicines"}`}
        </p>
      </div>

      <div role="group" aria-label="Kind of medicine" className="-mt-2 flex gap-2 overflow-x-auto pb-1 [scrollbar-width:none] sm:flex-wrap">
        {[{ kind: null, name: "All", icon: null }, ...KINDS].map(({ kind: one, name, icon: Icon }) => (
          <Chip key={name} chosen={kind === one} onClick={() => { setKind(one); setCurrentPage(1); }}>
            {Icon && <Icon className="h-4 w-4" />} {name}
          </Chip>
        ))}
      </div>

      {isLoading ? (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="h-44 animate-pulse rounded-3xl bg-surface-muted" />
          ))}
        </div>
      ) : error ? (
        <div className="space-y-4 rounded-3xl border border-border bg-surface px-5 py-12 text-center">
          <AlertCircle className="mx-auto h-10 w-10 text-danger" />
          <div>
            <h3 className="text-lg font-bold text-text-primary">The medicines couldn&apos;t be loaded</h3>
            <p className="mt-1 text-sm text-text-secondary">{error}</p>
          </div>
          <Button onClick={() => setAttempt((n) => n + 1)}>Try again</Button>
        </div>
      ) : data?.medicines.length ? (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {data.medicines.map((medicine, i) => (
              <MedicineCard key={medicine.medicine_id} medicine={medicine} order={Math.min(i, 8) / 2} />
            ))}
          </div>

          {totalPages > 1 && (
            <nav aria-label="Pages of medicines" className="flex items-center justify-center gap-2 pt-2">
              <Button variant="outline" size="icon" aria-label="Previous page" disabled={currentPage <= 1} onClick={() => goToPage(currentPage - 1)}>
                <ChevronLeft className="h-4 w-4" />
              </Button>
              {pageNumbers.map((n) => (
                <Button
                  key={n}
                  size="icon"
                  variant={n === currentPage ? "default" : "outline"}
                  aria-label={`Page ${n}`}
                  aria-current={n === currentPage ? "page" : undefined}
                  className={n === currentPage ? "" : "hidden sm:inline-flex"}
                  onClick={() => goToPage(n)}
                >
                  {n}
                </Button>
              ))}
              <span className="px-1 text-sm text-text-secondary">of {totalPages}</span>
              <Button variant="outline" size="icon" aria-label="Next page" disabled={currentPage >= totalPages} onClick={() => goToPage(currentPage + 1)}>
                <ChevronRight className="h-4 w-4" />
              </Button>
            </nav>
          )}
        </>
      ) : (
        <div className="space-y-4 rounded-3xl border border-border bg-surface px-5 py-12 text-center">
          <span className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-brand-light text-brand">
            <Search className="h-6 w-6" />
          </span>
          <div className="mx-auto max-w-md">
            <h3 className="text-lg font-bold text-text-primary">No medicine found</h3>
            <p className="mt-1 text-sm leading-relaxed text-text-secondary">
              {kind ? "Try all kinds of medicine, or check the spelling." : "Check the spelling, search by the ingredient printed on the strip, or scan the strip."}
            </p>
          </div>
          <div className="flex flex-wrap justify-center gap-3">
            {kind ? (
              <Button onClick={() => { setKind(null); setCurrentPage(1); }}>Show all kinds</Button>
            ) : (
              <Button onClick={() => router.push("/medidex/scan")}>Scan a strip</Button>
            )}
            <Button onClick={handleClearSearch} variant="outline">Clear search</Button>
          </div>
        </div>
      )}
    </div>
  );
}
