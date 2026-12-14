import subprocess
import os
import sys

# FIX: Set console to UTF-8 encoding
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

class FairyStockfish:
    def __init__(self, path_to_exe, variant_ini_path=None):
        print(f"Starting engine: {path_to_exe}")
        self.engine = subprocess.Popen(
            path_to_exe,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding='utf-8',
            errors='replace',
            bufsize=1
        )
        
        # Initialize UCI
        print("Sending UCI command...")
        self.send_command('uci')
        uci_output = self.read_output('uciok')
        print("UCI initialized")
        for line in uci_output:
            print(f"  {line}")
        
        # Load custom variant if provided
        if variant_ini_path:
            print(f"Loading variant from: {variant_ini_path}")
            safe_path = variant_ini_path.replace('\\', '/')
            self.send_command(f'setoption name VariantPath value {safe_path}')
            self.send_command('isready')
            ready_output = self.read_output('readyok')
            print("Variant loaded")
            for line in ready_output:
                print(f"  {line}")
        
    def send_command(self, command):
        print(f">>> {command}")
        try:
            self.engine.stdin.write(command + '\n')
            self.engine.stdin.flush()
        except UnicodeEncodeError:
            command_bytes = (command + '\n').encode('utf-8')
            self.engine.stdin.buffer.write(command_bytes)
            self.engine.stdin.buffer.flush()
        
    def read_output(self, stop_phrase='readyok', timeout_lines=100):
        """Read output until we see the stop phrase"""
        output = []
        line_count = 0
        while line_count < timeout_lines:
            line = self.engine.stdout.readline().strip()
            print(f"<<< {line}")
            output.append(line)
            line_count += 1
            if stop_phrase in line:
                break
        return output
    
    def get_best_move(self, fen, variant_name, depth=15):
        """Get the best move for a given position"""
        print(f"\n=== Getting best move for variant '{variant_name}' ===")
        
        # Set variant
        self.send_command(f'setoption name UCI_Variant value {variant_name}')
        self.send_command('isready')
        self.read_output('readyok')
        
        # Set position
        print(f"Setting position: {fen}")
        self.send_command(f'position fen {fen}')
        
        # Search for best move
        print(f"Searching to depth {depth}...")
        self.send_command(f'go depth {depth}')
        
        # Read until we get bestmove
        best_move = None
        line_count = 0
        while line_count < 1000:
            line = self.engine.stdout.readline().strip()
            print(f"<<< {line}")
            line_count += 1
            
            if line.startswith('bestmove'):
                best_move = line.split()[1]
                break
        
        if not best_move:
            print("WARNING: No best move found!")
                
        return best_move
    
    def quit(self):
        """Close the engine"""
        print("\nQuitting engine...")
        self.send_command('quit')
        self.engine.terminate()


# Test
print("=== STARTING TEST ===\n")

variant_ini_path = r"C:/Users/paper/OneDrive/Υπολογιστής/Chess with Python/testvar.ini"
engine_path = r"C:/Users/paper/OneDrive/Υπολογιστής/Chess with Python/fairy-stockfish-largeboard_x86-64.exe"

try:
    # Initialize with variant file
    engine = FairyStockfish(engine_path, variant_ini_path)
    
    # Generate FEN
    fen = "rnbhcmakmcebnr/pppppppppppppp/14/14/14/14/14/14/14/14/5C8/14/PPPPPPPPPPPPPP/RNBH1MAKMCEBNR b ANan - 0 1"
    
    # Get best move
    best_move = engine.get_best_move(fen, variant_name="XXL14", depth=5)
    
    print('\n=== RESULT ===')
    print(f"Best move: {best_move}")
    
    engine.quit()
    
except Exception as e:
    print(f"\nERROR: {e}")
    import traceback
    traceback.print_exc()

print("\n=== TEST COMPLETE ===")