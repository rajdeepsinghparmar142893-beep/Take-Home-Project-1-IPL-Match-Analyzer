"""Interactive command-line entry point for IPL Match Analyzer."""

from analyzer import IPLMatchAnalyzer


def print_overview(analyzer: IPLMatchAnalyzer) -> None:
    overview = analyzer.dataset_overview()
    print(f"\nRows: {overview['rows']} | Columns: {overview['columns']}")
    print("Column names:", ", ".join(overview["column_names"]))
    print("\nData types:")
    for name, dtype in overview["data_types"].items(): print(f"  {name}: {dtype}")
    print("\nMissing values:")
    for name, count in overview["missing_values"].items(): print(f"  {name}: {count}")
    print("\nSeasons covered:", ", ".join(overview["seasons"]))


def menu() -> None:
    try:
        analyzer = IPLMatchAnalyzer()
    except FileNotFoundError as error:
        print(error)
        return
    actions = """\nIPL MATCH ANALYZER\n1. Dataset overview\n2. Team performance\n3. Toss analysis\n4. Venue analysis\n5. Top 10 Player of the Match winners\n6. Head-to-head record\n7. Display charts\n8. Save summary report\n0. Exit"""
    while True:
        print(actions)
        choice = input("Choose an option (0-8): ").strip()
        if choice == "0":
            print("Goodbye!")
            break
        if choice not in {str(number) for number in range(1, 9)}:
            print("Invalid option. Enter a number from 0 to 8.")
            continue
        if choice == "1": print_overview(analyzer)
        elif choice == "2": print("\n", analyzer.team_performance().to_string())
        elif choice == "3":
            print("\n", *[f"{key.replace('_', ' ').title()}: {value}" for key, value in analyzer.toss_analysis().items()], sep="\n")
        elif choice == "4":
            venue, result = analyzer.venue_analysis(input("Venue name: "))
            print(f"\n{venue}: {result}" if result else "Unknown venue. Check the spelling and try again.")
        elif choice == "5": print("\n", analyzer.top_players().to_string())
        elif choice == "6":
            first, second = input("First team: "), input("Second team: ")
            team_a, team_b, result = analyzer.head_to_head(first, second)
            print(f"\n{team_a} vs {team_b}: {result}" if result else "Unknown teams, or the same team was entered twice.")
        elif choice == "7": analyzer.plot_charts()
        else:
            try:
                print(f"Report saved to {analyzer.save_report(input('File name (.txt or .csv): '))}")
            except OSError as error:
                print(f"Could not save report: {error}")


if __name__ == "__main__":
    menu()
