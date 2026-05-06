#compdef iqos

# compdef is only available after compinit. Guard against early sourcing.
if ! type compdef &>/dev/null; then
    autoload -Uz compinit
    compinit
fi

_iqos() {
    local -a commands
    commands=(
        'add:Register a new iQOS pack in the background'
        'stats:Retrieve current smoking statistics'
        'backup:Create a local file backup of the packs.db sqlite database'
        'install:Install the application tracking globally'
    )
    
    if (( CURRENT == 2 )); then
        _describe -t commands "iqos commands" commands
        return
    fi
    
    local cmd=${words[2]}
    
    if [[ "$cmd" == "add" ]]; then
        if (( CURRENT == 3 )); then
            local -a jans
            # Fetch JAN codes purely via the global wrapper completely independent of Python bounds
            jans=($(iqos _autocomplete 2>/dev/null))
            
            _describe -t jans "JAN Codes" jans
        elif (( CURRENT == 4 )); then
            _message "12-digit Pack Code"
        fi
    elif [[ "$cmd" == "stats" ]]; then
        if (( CURRENT == 3 )); then
            local -a opts
            opts=('--json:Output cleanly in JSON format')
            _describe -t opts "options" opts
        fi
    fi
}

compdef _iqos iqos
