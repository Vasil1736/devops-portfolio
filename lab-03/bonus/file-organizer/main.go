
package main

import (
	"flag"
	"fmt"
	"os"
	"path/filepath"
	"strings"
)

func getCategory(extension string) string {
	extension = strings.ToLower(extension)

	switch extension {
	case ".doc", ".docx", ".pdf", ".txt", ".odt", ".rtf":
		return "Documents"

	case ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg":
		return "Images"

	case ".mp4", ".avi", ".mkv", ".mov", ".wmv":
		return "Videos"

	case ".zip", ".rar", ".7z", ".tar", ".gz":
		return "Archives"

	default:
		return ""
	}
}

func organizeFiles(source string, dryRun bool) error {
	entries, err := os.ReadDir(source)
	if err != nil {
		return err
	}

	moved := 0

	for _, entry := range entries {
		if entry.IsDir() {
			continue
		}

		fileName := entry.Name()
		extension := filepath.Ext(fileName)
		category := getCategory(extension)

		if category == "" {
			continue
		}

		oldPath := filepath.Join(source, fileName)
		newDir := filepath.Join(source, category)
		newPath := filepath.Join(newDir, fileName)

		if dryRun {
			fmt.Printf("[DRY RUN] %s -> %s\n", fileName, category)
			moved++
			continue
		}

		err := os.MkdirAll(newDir, 0755)
		if err != nil {
			return err
		}

		if _, err := os.Stat(newPath); err == nil {
			fmt.Printf("Skipped (already exists): %s\n", fileName)
			continue
		}

		err = os.Rename(oldPath, newPath)
		if err != nil {
			fmt.Printf("Error moving %s: %v\n", fileName, err)
			continue
		}

		fmt.Printf("Moved: %s -> %s\n", fileName, category)
		moved++
	}

	fmt.Printf("\nFiles processed: %d\n", moved)

	return nil
}

func main() {
	directory := flag.String("dir", ".", "Directory to organize")
	dryRun := flag.Bool("dry-run", false, "Preview changes without moving files")

	flag.Parse()

	absolutePath, err := filepath.Abs(*directory)
	if err != nil {
		fmt.Println("Error:", err)
		os.Exit(1)
	}

	fmt.Println("FILE ORGANIZER")
	fmt.Println("==============================")
	fmt.Println("Directory:", absolutePath)

	if *dryRun {
		fmt.Println("Mode: DRY RUN")
	} else {
		fmt.Println("Mode: ORGANIZE")
	}

	err = organizeFiles(absolutePath, *dryRun)
	if err != nil {
		fmt.Println("Error:", err)
		os.Exit(1)
	}
}
