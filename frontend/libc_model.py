"""What the frontend assumes about functions it has no body for."""

# Functions that release their first argument.
DEALLOCATORS = {"free", "cfree"}

ALL = "all"  # every pointer argument

# Library functions that read or write through pointer arguments, with the
# positions of those arguments. Passing a freed pointer in one of these
# positions is a use.
LIBC_DEREF = {
    "memcpy": (0, 1), "memmove": (0, 1), "memset": (0,), "memcmp": (0, 1),
    "memchr": (0,), "bcopy": (0, 1), "bzero": (0,),
    "strlen": (0,), "strnlen": (0,), "strcpy": (0, 1), "strncpy": (0, 1),
    "strcat": (0, 1), "strncat": (0, 1), "strcmp": (0, 1),
    "strncmp": (0, 1), "strcasecmp": (0, 1), "strncasecmp": (0, 1),
    "strchr": (0,), "strrchr": (0,), "strstr": (0, 1), "strdup": (0,),
    "strndup": (0,), "strpbrk": (0, 1), "strspn": (0, 1),
    "strcspn": (0, 1), "strtok": (0, 1), "strtol": (0,), "strtoul": (0,),
    "strtoll": (0,), "strtoull": (0,), "strtod": (0,), "atoi": (0,),
    "atol": (0,), "atof": (0,),
    "wcslen": (0,), "wcscpy": (0, 1), "wcsncpy": (0, 1), "wcscat": (0, 1),
    "wcscmp": (0, 1), "wmemset": (0,), "wmemcpy": (0, 1),
    "puts": (0,), "fputs": (0, 1), "fputc": (1,), "putc": (1,),
    "fwrite": (0, 3), "fread": (0, 3), "fgets": (0, 2), "fgetc": (0,),
    "getc": (0,), "fclose": (0,), "fflush": (0,), "fseek": (0,),
    "ftell": (0,), "feof": (0,), "ferror": (0,), "fileno": (0,),
    "rewind": (0,), "perror": (0,),
    "read": (1,), "write": (1,), "recv": (1,), "send": (1,),
    "printf": ALL, "fprintf": ALL, "sprintf": ALL, "snprintf": ALL,
    "wprintf": ALL, "fwprintf": ALL, "swprintf": ALL,
    "scanf": ALL, "sscanf": ALL, "fscanf": ALL,
    "__isoc99_scanf": ALL, "__isoc99_sscanf": ALL, "__isoc99_fscanf": ALL,
    "vprintf": (0,), "vfprintf": (0, 1), "vsprintf": (0, 1),
    "vsnprintf": (0, 2),
    "realloc": (0,), "qsort": (0,), "bsearch": (0, 1),
    "open": (0,), "fopen": (0, 1), "stat": (0, 1), "lstat": (0, 1),
    "unlink": (0,), "rename": (0, 1), "access": (0,), "chmod": (0,),
    "mkdir": (0,), "opendir": (0,), "readlink": (0, 1), "getenv": (0,),
    "system": (0,),
}
